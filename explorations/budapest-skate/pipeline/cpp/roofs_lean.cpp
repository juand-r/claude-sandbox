// How well the outline of a house lies on the edges of an aerial photograph when it is moved by whole pixels. For pipeline/roofs_lean.py, which explains what it is for.

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

// gx, gy: slope of the picture to the right and down, h rows of w pixels, length at most 1.
// first [houses + 1]: numbers of the points of each house in points [.., 4]: column, row, and the direction out of the house (right, down).
// reach [houses]: the outline is moved by -reach to +reach pixels both ways; the (2 reach + 1)^2 results, row by row, go to out + at[house].
// A result is the mean over the outline of the slope across it, 255 = a perfect edge everywhere. Points that leave the picture count as no edge.
extern "C" void outlines_on_edges(const float* gx, const float* gy, int w, int h, int houses, const int64_t* first, const float* points, const int32_t* reach, const int64_t* at, uint8_t* out) {
    std::vector<float> sum;
    for (int b = 0; b < houses; b++) {
        const int r = reach[b], side = 2 * r + 1;
        sum.assign(size_t(side) * side, 0.0f);
        for (int64_t k = first[b]; k < first[b + 1]; k++) {
            const int c = int(std::lround(points[4 * k])), y = int(std::lround(points[4 * k + 1]));
            const float nx = points[4 * k + 2], ny = points[4 * k + 3];
            const int from = std::max(-r, -c), to = std::min(r, w - 1 - c);
            for (int dy = std::max(-r, -y); dy <= std::min(r, h - 1 - y); dy++) {
                const float *a = gx + size_t(y + dy) * w + c, *q = gy + size_t(y + dy) * w + c;
                float* s = sum.data() + size_t(dy + r) * side + r;
                for (int dx = from; dx <= to; dx++) s[dx] += std::fabs(a[dx] * nx + q[dx] * ny);
            }
        }
        const float n = 255.0f / std::max<int64_t>(first[b + 1] - first[b], 1);
        for (size_t i = 0; i < sum.size(); i++) out[at[b] + i] = uint8_t(std::min(255.0f, sum[i] * n + 0.5f));
    }
}

// Mean of a picture (0 to 1, h rows of w pixels) over the points of each house, for the same moves as above.  points [.., 2]: column, row; out: float.  What lies outside the picture counts as 1.
extern "C" void means_inside(const float* picture, int w, int h, int houses, const int64_t* first, const float* points, const int32_t* reach, const int64_t* at, float* out) {
    for (int b = 0; b < houses; b++) {
        const int r = reach[b], side = 2 * r + 1;
        float* sum = out + at[b];
        std::fill(sum, sum + size_t(side) * side, 0.0f);
        for (int64_t k = first[b]; k < first[b + 1]; k++) {
            const int c = int(std::lround(points[2 * k])), y = int(std::lround(points[2 * k + 1]));
            for (int dy = -r; dy <= r; dy++) {
                float* s = sum + size_t(dy + r) * side + r;
                if (y + dy < 0 || y + dy >= h) { for (int dx = -r; dx <= r; dx++) s[dx] += 1.0f; continue; }
                const float* a = picture + size_t(y + dy) * w + c;
                for (int dx = -r; dx <= r; dx++) s[dx] += c + dx < 0 || c + dx >= w ? 1.0f : a[dx];
            }
        }
        const float n = 1.0f / std::max<int64_t>(first[b + 1] - first[b], 1);
        for (int i = 0; i < side * side; i++) sum[i] *= n;
    }
}
