// Small dense Conway's Life stepper (B3/S23) for component work.
// Grid: rows x words of uint64, bit i of word w is column 64*w+i. Cells outside are dead.
#include <cstdint>
#include <cstring>
#include <vector>
typedef uint64_t u64;

static inline void full(u64 a,u64 b,u64 c,u64&s,u64&k){u64 t=a^b;s=t^c;k=(a&b)|(t&c);}

extern "C" void life_run(u64* g,int words,int rows,int gens){
  std::vector<u64> a((size_t)(rows+2)*(words+2),0), b(a.size(),0);
  const int S=words+2;
  for(int y=0;y<rows;y++) memcpy(&a[(size_t)(y+1)*S+1],g+(size_t)y*words,words*8);
  for(int t=0;t<gens;t++){
    for(int y=1;y<=rows;y++){
      const u64*U=&a[(size_t)(y-1)*S],*M=&a[(size_t)y*S],*D=&a[(size_t)(y+1)*S];
      u64*O=&b[(size_t)y*S];
      for(int x=1;x<=words;x++){
        u64 ul=(U[x]<<1)|(U[x-1]>>63),ur=(U[x]>>1)|(U[x+1]<<63);
        u64 ml=(M[x]<<1)|(M[x-1]>>63),mr=(M[x]>>1)|(M[x+1]<<63);
        u64 dl=(D[x]<<1)|(D[x-1]>>63),dr=(D[x]>>1)|(D[x+1]<<63);
        u64 s0,c0,s1,c1,s2,c2,s3,c3,o,t4;
        full(ul,U[x],ur,s0,c0);
        full(dl,D[x],dr,s1,c1);
        s2=ml^mr;c2=ml&mr;
        full(s0,s1,s2,o,c3);           // ones
        full(c0,c1,c2,s3,t4);          // twos part, fours
        u64 tw=s3^c3, four=t4|(s3&c3); // twos, >=4
        O[x]=(tw&~four)&(o|M[x]);
      }
    }
    a.swap(b);
    // keep border dead
    for(int y=0;y<rows+2;y++){a[(size_t)y*S]=0;a[(size_t)y*S+S-1]=0;}
    memset(&a[0],0,S*8);memset(&a[(size_t)(rows+1)*S],0,S*8);
  }
  for(int y=0;y<rows;y++) memcpy(g+(size_t)y*words,&a[(size_t)(y+1)*S+1],words*8);
}
