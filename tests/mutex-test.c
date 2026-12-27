typedef unsigned short W;
__declspec(dllimport) void *LoadLibraryW(const W*);
__declspec(dllimport) void *GetProcAddress(void *, const char *);
__declspec(dllimport) void ExitProcess(unsigned int);
typedef int (*MtxFn)(void *);
struct Mtx {int type; void *reserved[8]; int owner, depth;};
static struct Mtx m = {2,{0},-1,0};
void start(void)
{
 void *dll=LoadLibraryW(L"MSVCP140.dll");
 if(!dll) ExitProcess(20);
 MtxFn lock=(MtxFn)GetProcAddress(dll,"_Mtx_lock");
 MtxFn unlock=(MtxFn)GetProcAddress(dll,"_Mtx_unlock");
 if(!lock||!unlock) ExitProcess(21);
 if(lock(&m)||m.depth!=1) ExitProcess(22);
 if(unlock(&m)||m.depth!=0) ExitProcess(23);
 ExitProcess(0);
}
