// Minimal GGUF v3 reader (mmap): tensor lookup and row dequantization for the types LFM3 files use.
#pragma once
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unordered_map>

[[noreturn]] inline void die(const std::string& m) { fprintf(stderr, "error: %s\n", m.c_str()); exit(1); }

enum GType : uint32_t { G_F32 = 0, G_F16 = 1, G_Q4_0 = 2, G_Q8_0 = 8, G_Q6_K = 14, G_I8 = 24, G_BF16 = 30 };

struct GTensor {
    std::string name; uint32_t type; int64_t ne[4]; const uint8_t* data;
    size_t row_bytes() const {
        switch (type) {
            case G_F32: return ne[0] * 4; case G_I8: return ne[0]; case G_F16: case G_BF16: return ne[0] * 2;
            case G_Q4_0: return ne[0] / 32 * 18; case G_Q8_0: return ne[0] / 32 * 34; case G_Q6_K: return ne[0] / 256 * 210;
        }
        die("unsupported tensor type in " + name);
    }
    const uint8_t* row(int64_t r) const { return data + r * row_bytes(); }
    // dequantize row r to floats
    void row_f32(int64_t r, float* out) const {
        const uint8_t* p = row(r); const int64_t n = ne[0];
        auto h = [](const uint8_t* q) { _Float16 v; memcpy(&v, q, 2); return (float)v; };
        switch (type) {
            case G_F32: memcpy(out, p, n * 4); break;
            case G_F16: for (int64_t i = 0; i < n; i++) out[i] = h(p + 2 * i); break;
            case G_BF16: for (int64_t i = 0; i < n; i++) { uint32_t u = (uint32_t)(p[2 * i] | p[2 * i + 1] << 8) << 16; memcpy(out + i, &u, 4); } break;
            case G_Q4_0: for (int64_t b = 0; b < n / 32; b++, p += 18) { float d = h(p);
                for (int j = 0; j < 16; j++) out[b * 32 + j] = d * ((p[2 + j] & 15) - 8), out[b * 32 + 16 + j] = d * ((p[2 + j] >> 4) - 8); } break;
            case G_Q8_0: for (int64_t b = 0; b < n / 32; b++, p += 34) { float d = h(p); for (int j = 0; j < 32; j++) out[b * 32 + j] = d * (int8_t)p[2 + j]; } break;
            case G_Q6_K: for (int64_t b = 0; b < n / 256; b++, p += 210) {  // ql[128], qh[64], scales[16], d
                const uint8_t *ql = p, *qh = p + 128; const int8_t* sc = (const int8_t*)(p + 192); float d = h(p + 208), *o = out + b * 256;
                for (int j = 0; j < 256; j += 128, ql += 64, qh += 32, sc += 8, o += 128)
                    for (int l = 0; l < 32; l++) {
                        o[l]      = d * sc[l / 16]     * (int8_t)(((ql[l] & 15) | ((qh[l] >> 0) & 3) << 4) - 32);
                        o[l + 32] = d * sc[2 + l / 16] * (int8_t)(((ql[l + 32] & 15) | ((qh[l] >> 2) & 3) << 4) - 32);
                        o[l + 64] = d * sc[4 + l / 16] * (int8_t)(((ql[l] >> 4) | ((qh[l] >> 4) & 3) << 4) - 32);
                        o[l + 96] = d * sc[6 + l / 16] * (int8_t)(((ql[l + 32] >> 4) | ((qh[l] >> 6) & 3) << 4) - 32);
                    }
            } break;
            default: die("unsupported tensor type in " + name);
        }
    }
};

struct GGUF {
    std::unordered_map<std::string, GTensor> t;
    explicit GGUF(const std::string& path) {
        int fd = open(path.c_str(), O_RDONLY); if (fd < 0) die("cannot open " + path);
        struct stat st; fstat(fd, &st);
        base = (const uint8_t*)mmap(nullptr, st.st_size, PROT_READ, MAP_PRIVATE, fd, 0); close(fd);
        if (base == MAP_FAILED) die("mmap failed: " + path);
        p = base; if (memcmp(p, "GGUF", 4)) die("not a GGUF file: " + path);
        p += 4; if (u32() != 3) die("GGUF version is not 3");
        uint64_t nt = u64(), nkv = u64(); uint64_t align = 32;
        for (uint64_t i = 0; i < nkv; i++) { std::string k = str(); uint32_t ty = u32(); if (k == "general.alignment") { align = u32(); } else skip(ty); }
        for (uint64_t i = 0; i < nt; i++) {
            GTensor g; g.name = str(); uint32_t nd = u32(); for (int d = 0; d < 4; d++) g.ne[d] = 1;
            for (uint32_t d = 0; d < nd; d++) g.ne[d] = u64();
            g.type = u32(); g.data = (const uint8_t*)u64(); t[g.name] = g;
        }
        size_t off = ((p - base) + align - 1) / align * align;
        for (auto& [k, g] : t) g.data = base + off + (size_t)g.data;
    }
    const GTensor& operator[](const std::string& n) const { auto i = t.find(n); if (i == t.end()) die("missing tensor " + n); return i->second; }
private:
    const uint8_t *base, *p;
    uint32_t u32() { uint32_t v; memcpy(&v, p, 4); p += 4; return v; }
    uint64_t u64() { uint64_t v; memcpy(&v, p, 8); p += 8; return v; }
    std::string str() { uint64_t n = u64(); std::string s((const char*)p, n); p += n; return s; }
    void skip(uint32_t ty) {
        static const int sz[] = {1, 1, 2, 2, 4, 4, 4, 1, 0, 0, 8, 8, 8};
        if (ty == 8) { uint64_t n = u64(); p += n; }
        else if (ty == 9) { uint32_t e = u32(); uint64_t n = u64(); for (uint64_t i = 0; i < n; i++) skip(e); }
        else p += sz[ty];
    }
};
