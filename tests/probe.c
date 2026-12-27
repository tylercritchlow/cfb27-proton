typedef unsigned int U;
typedef unsigned short W;
typedef int (*FindFn)(const W*,U,U*,W**,U*,W*,U*);
__declspec(dllimport) void *GetModuleHandleW(const W*);
__declspec(dllimport) void *GetProcAddress(void *, const char *);
__declspec(dllimport) void ExitProcess(U);
#define CHECK(test,n) do { if (!(test)) ExitProcess(n); } while(0)
void start(void)
{
    FindFn find=(FindFn)GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "FindPackagesByPackageFamily");
    U count=0, length=0, properties[8]={99,99}, needed, n;
    W *names[8], buffer[1024];
    const W *family=L"Microsoft.VCLibs.140.00_8wekyb3d8bbwe";
    CHECK(find,10);
    CHECK(find(family,16,0,0,&length,0,0)==87,11);
    CHECK(find(family,16,&count,0,0,0,0)==87,12);
    CHECK(!find(L"Missing.Test_8wekyb3d8bbwe",16,&count,0,&length,0,0) && !count && !length,13);
    CHECK(find(family,16,&count,0,&length,0,0)==122,14);
    CHECK(count && count<=8 && length && length<=1024,15);
    n=count; needed=length;
    CHECK(!find(family,16,&count,names,&length,buffer,properties),16);
    CHECK(count==n && length==needed && names[0]==buffer && buffer[0]=='M' && !properties[0],17);
    count=1; length=1;
    CHECK(find(family,16,&count,names,&length,buffer,properties)==122 && length==needed,18);
    ExitProcess(0);
}
