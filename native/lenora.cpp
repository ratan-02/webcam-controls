// Lenora per-user DirectShow push source. One RGB24 format, no physical camera access.
#include <windows.h>
#include <dshow.h>
#include <ks.h>
#include <ksmedia.h>
#include <stdlib.h>
void* operator new(size_t n){return HeapAlloc(GetProcessHeap(),HEAP_ZERO_MEMORY,n);}
void operator delete(void*p) noexcept {HeapFree(GetProcessHeap(),0,p);}
void operator delete(void*p,size_t) noexcept {HeapFree(GetProcessHeap(),0,p);}
static const GUID id={0x9cf3747d,0x39f3,0x427e,{0xb6,0x54,0xed,0x57,0x9a,0x14,0x16,0x82}};
constexpr int W=1920,H=1080,N=W*H*3;
static LONG objects=0;
struct Object { LONG refs=1; Object(){InterlockedIncrement(&objects);} ~Object(){InterlockedDecrement(&objects);} };
#define REFCOUNT ULONG AddRef() override{return InterlockedIncrement(&refs);} ULONG Release() override{LONG n=InterlockedDecrement(&refs);if(!n)delete this;return n;}
#define Q(T) if(i==IID_##T){*o=static_cast<T*>(this);AddRef();return S_OK;}
#define NO *o=nullptr;return E_NOINTERFACE;
static HRESULT format(AM_MEDIA_TYPE*t){
 if(!t)return E_POINTER;
 auto v=(VIDEOINFOHEADER*)CoTaskMemAlloc(sizeof(VIDEOINFOHEADER));if(!v)return E_OUTOFMEMORY;
 *v={};v->AvgTimePerFrame=333333;
 auto &b=v->bmiHeader;b.biSize=sizeof(b);b.biWidth=W;b.biHeight=H;b.biPlanes=1;b.biBitCount=24;b.biSizeImage=N;
 *t={};t->majortype=MEDIATYPE_Video;t->subtype=MEDIASUBTYPE_RGB24;t->formattype=FORMAT_VideoInfo;
 t->bFixedSizeSamples=TRUE;t->lSampleSize=N;t->cbFormat=sizeof(*v);t->pbFormat=(BYTE*)v;return S_OK;
}
static HRESULT allocate(AM_MEDIA_TYPE** t){
 if(!t)return E_POINTER;*t=(AM_MEDIA_TYPE*)CoTaskMemAlloc(sizeof(AM_MEDIA_TYPE));return format(*t);
}
template<class I,class V> struct Items final:I,Object{
 IPin *pin;bool done=false;
 Items(IPin*p):pin(p){pin->AddRef();}
 ~Items(){pin->Release();}
 REFCOUNT
 HRESULT QueryInterface(REFIID i,void**o)override{
 if(i==IID_IUnknown||i==(isPin()?IID_IEnumPins:IID_IEnumMediaTypes)){*o=static_cast<I*>(this);AddRef();return S_OK;}NO}
 bool isPin(){return __is_same(V,IPin);}
 HRESULT Next(ULONG n,V**p,ULONG*f)override{
 if(f)*f=0;if(!n)return S_OK;if(done)return S_FALSE;if(!p)return E_POINTER;
 if constexpr(__is_same(V,IPin)){*p=pin;pin->AddRef();}else{HRESULT hr=allocate(p);if(FAILED(hr))return hr;}
 done=true;if(f)*f=1;return n==1?S_OK:S_FALSE;}
 HRESULT Skip(ULONG n)override{if(!n)return S_OK;bool d=done;done=true;return !d&&n==1?S_OK:S_FALSE;}
 HRESULT Reset()override{done=false;return S_OK;}
 HRESULT Clone(I**p)override{auto x=new Items(pin);x->done=done;*p=x;return S_OK;}
};
struct Camera;
struct Output final:IPin,IAMStreamConfig,IKsPropertySet {
 IBaseFilter *owner;
 IPin *peer=nullptr; IMemInputPin *sink=nullptr;IMemAllocator*allocator=nullptr;
 Output(IBaseFilter*o):owner(o){}
 ULONG AddRef()override{return owner->AddRef();}
 ULONG Release()override{return owner->Release();}
 HRESULT QueryInterface(REFIID i,void**o)override{
 if(i==IID_IUnknown){*o=static_cast<IPin*>(this);AddRef();return S_OK;}
 Q(IPin) Q(IAMStreamConfig) Q(IKsPropertySet) NO}
 HRESULT QueryPinInfo(PIN_INFO*p)override{p->pFilter=owner;AddRef();p->dir=PINDIR_OUTPUT;memcpy(p->achName,L"Capture",16);return S_OK;}
 HRESULT QueryDirection(PIN_DIRECTION*d)override{*d=PINDIR_OUTPUT;return S_OK;}
 HRESULT QueryId(LPWSTR*p)override{*p=(LPWSTR)CoTaskMemAlloc(16);memcpy(*p,L"Capture",16);return S_OK;}
 HRESULT ConnectedTo(IPin**p)override{*p=peer;if(!peer)return VFW_E_NOT_CONNECTED;peer->AddRef();return S_OK;}
 HRESULT ConnectionMediaType(AM_MEDIA_TYPE*t)override{return peer?format(t):VFW_E_NOT_CONNECTED;}
 HRESULT QueryAccept(const AM_MEDIA_TYPE*t)override{
 if(!t||t->majortype!=MEDIATYPE_Video||t->subtype!=MEDIASUBTYPE_RGB24||t->formattype!=FORMAT_VideoInfo||!t->pbFormat||t->cbFormat<sizeof(VIDEOINFOHEADER))return S_FALSE;
 auto &b=((VIDEOINFOHEADER*)t->pbFormat)->bmiHeader;return b.biWidth==W&&b.biHeight==H&&b.biBitCount==24?S_OK:S_FALSE;}
 HRESULT EnumMediaTypes(IEnumMediaTypes**p)override{*p=new Items<IEnumMediaTypes,AM_MEDIA_TYPE>(this);return S_OK;}
 HRESULT Connect(IPin*p,const AM_MEDIA_TYPE*t)override{
 if(peer)return VFW_E_ALREADY_CONNECTED;
 if(t&&t->subtype!=GUID_NULL&&t->subtype!=MEDIASUBTYPE_RGB24)return VFW_E_TYPE_NOT_ACCEPTED;
 AM_MEDIA_TYPE mt;auto hr=format(&mt);if(FAILED(hr))return hr;
 hr=p->ReceiveConnection(this,&mt);CoTaskMemFree(mt.pbFormat);if(hr!=S_OK)return hr;
 peer=p;p->AddRef();
 hr=p->QueryInterface(IID_IMemInputPin,(void**)&sink);
 if(SUCCEEDED(hr))hr=sink->GetAllocator(&allocator);
 if(sink&&!allocator)hr=CoCreateInstance(CLSID_MemoryAllocator,nullptr,CLSCTX_INPROC_SERVER,IID_IMemAllocator,(void**)&allocator);
 ALLOCATOR_PROPERTIES ask={3,N,1,0},got={};
 if(SUCCEEDED(hr))hr=allocator->SetProperties(&ask,&got);
 if(SUCCEEDED(hr)&&got.cbBuffer<N)hr=E_FAIL;
 if(SUCCEEDED(hr))hr=sink->NotifyAllocator(allocator,FALSE);
 if(FAILED(hr)){p->Disconnect();Disconnect();}return hr;}
 HRESULT Disconnect()override{
 if(!peer)return S_FALSE;
 if(allocator){allocator->Release();allocator=nullptr;}
 if(sink){sink->Release();sink=nullptr;}
 peer->Release();peer=nullptr;return S_OK;}
 HRESULT ReceiveConnection(IPin*,const AM_MEDIA_TYPE*)override{return E_UNEXPECTED;}
 HRESULT QueryInternalConnections(IPin**,ULONG*)override{return E_NOTIMPL;}
 HRESULT EndOfStream()override{return E_UNEXPECTED;}
 HRESULT BeginFlush()override{return E_UNEXPECTED;}
 HRESULT EndFlush()override{return E_UNEXPECTED;}
 HRESULT NewSegment(REFERENCE_TIME,REFERENCE_TIME,double)override{return E_UNEXPECTED;}
 HRESULT SetFormat(AM_MEDIA_TYPE*t)override{return QueryAccept(t)==S_OK?S_OK:VFW_E_INVALIDMEDIATYPE;}
 HRESULT GetFormat(AM_MEDIA_TYPE**t)override{return allocate(t);}
 HRESULT GetNumberOfCapabilities(int*n,int*s)override{*n=1;*s=sizeof(VIDEO_STREAM_CONFIG_CAPS);return S_OK;}
 HRESULT GetStreamCaps(int k,AM_MEDIA_TYPE**t,BYTE*a)override{
 if(k)return S_FALSE;auto &v=*(VIDEO_STREAM_CONFIG_CAPS*)a;v={};v.guid=FORMAT_VideoInfo;
 v.InputSize=v.MinCroppingSize=v.MaxCroppingSize=v.MinOutputSize=v.MaxOutputSize={W,H};
 v.MinFrameInterval=v.MaxFrameInterval=333333;v.MinBitsPerSecond=v.MaxBitsPerSecond=N*240;return allocate(t);}
 HRESULT Set(REFGUID,DWORD,void*,DWORD,void*,DWORD)override{return E_NOTIMPL;}
 HRESULT Get(REFGUID g,DWORD n,void*,DWORD,void*d,DWORD size,DWORD*used)override{
 if(g!=AMPROPSETID_Pin||n!=AMPROPERTY_PIN_CATEGORY)return E_NOTIMPL;
 if(used)*used=sizeof(GUID);if(d){if(size<sizeof(GUID))return E_INVALIDARG;*(GUID*)d=PIN_CATEGORY_CAPTURE;}return S_OK;}
 HRESULT QuerySupported(REFGUID g,DWORD n,DWORD*p)override{
 if(g!=AMPROPSETID_Pin||n!=AMPROPERTY_PIN_CATEGORY)return E_NOTIMPL;*p=KSPROPERTY_SUPPORT_GET;return S_OK;}
};
struct Camera final:IBaseFilter,Object{
 Output pin{this};IFilterGraph*graph=nullptr;IReferenceClock*clock=nullptr;
 FILTER_STATE state=State_Stopped; HANDLE stop=CreateEventW(nullptr,TRUE,FALSE,nullptr),worker=nullptr;
 ~Camera(){Stop();CloseHandle(stop);pin.Disconnect();SetSyncSource(nullptr);}
 REFCOUNT
 HRESULT QueryInterface(REFIID i,void**o)override{Q(IUnknown) Q(IPersist) Q(IMediaFilter) Q(IBaseFilter) NO}
 HRESULT GetClassID(CLSID*c)override{*c=id;return S_OK;}
 HRESULT GetState(DWORD,FILTER_STATE*s)override{*s=state;return state==State_Paused?VFW_S_CANT_CUE:S_OK;}
 HRESULT SetSyncSource(IReferenceClock*c)override{if(c)c->AddRef();if(clock)clock->Release();clock=c;return S_OK;}
 HRESULT GetSyncSource(IReferenceClock**p)override{*p=clock;if(clock)clock->AddRef();return S_OK;}
 HRESULT EnumPins(IEnumPins**p)override{*p=new Items<IEnumPins,IPin>(&pin);return S_OK;}
 HRESULT FindPin(LPCWSTR n,IPin**p)override{if(wcscmp(n,L"Capture"))return VFW_E_NOT_FOUND;*p=&pin;AddRef();return S_OK;}
 HRESULT QueryFilterInfo(FILTER_INFO*f)override{memcpy(f->achName,L"Lenora Camera",28);f->pGraph=graph;if(graph)graph->AddRef();return S_OK;}
 HRESULT JoinFilterGraph(IFilterGraph*g,LPCWSTR)override{graph=g;return S_OK;}
 HRESULT QueryVendorInfo(LPWSTR*)override{return E_NOTIMPL;}
 HRESULT Stop()override{
 if(worker){SetEvent(stop);pin.peer->BeginFlush();pin.allocator->Decommit();WaitForSingleObject(worker,INFINITE);CloseHandle(worker);worker=nullptr;pin.peer->EndFlush();}
 state=State_Stopped;return S_OK;}
 HRESULT Pause()override{Stop();state=State_Paused;return S_OK;}
 HRESULT Run(REFERENCE_TIME)override{
 if(!worker&&pin.allocator){ResetEvent(stop);auto hr=pin.allocator->Commit();if(FAILED(hr))return hr;
 worker=CreateThread(nullptr,0,[](LPVOID o)->DWORD{return ((Camera*)o)->send();},this,0,nullptr);if(!worker)return E_FAIL;}
 state=State_Running;return S_OK;}
 DWORD send(){
 HANDLE map=nullptr;BYTE*src=nullptr;
 auto base=GetTickCount64();LONGLONG count=0;
 while(WaitForSingleObject(stop,0)==WAIT_TIMEOUT){
 if(!map){map=OpenFileMappingW(FILE_MAP_READ,FALSE,L"Local\\LenoraVideo02");if(map)src=(BYTE*)MapViewOfFile(map,FILE_MAP_READ,0,0,64+2*N);}
 IMediaSample*s=nullptr;if(FAILED(pin.allocator->GetBuffer(&s,nullptr,nullptr,0)))break;
 BYTE*p=nullptr;if(FAILED(s->GetPointer(&p))||s->GetSize()<N){s->Release();break;}
 auto tick=GetTickCount64();
 if(src&&tick-*(volatile ULONGLONG*)src<600)memcpy(p,src+64+N*(src[8]&1),N);else memset(p,0,N);
 s->SetActualDataLength(N);REFERENCE_TIME t=(tick-base)*10000,e=t+333333;s->SetTime(&t,&e);s->SetSyncPoint(TRUE);
 auto hr=pin.sink->Receive(s);s->Release();if(FAILED(hr))break;
 auto delay=(LONGLONG)(base+(++count*1000/30)-GetTickCount64());
 if(delay>0)WaitForSingleObject(stop,(DWORD)delay);else count=(GetTickCount64()-base)*30/1000;}
 if(src)UnmapViewOfFile(src);if(map)CloseHandle(map);return 0;}
};
struct Factory final:IClassFactory,Object{
 REFCOUNT
 HRESULT QueryInterface(REFIID i,void**o)override{Q(IUnknown) Q(IClassFactory) NO}
 HRESULT CreateInstance(IUnknown*outer,REFIID i,void**o)override{if(outer)return CLASS_E_NOAGGREGATION;auto a=new Camera;auto hr=a->QueryInterface(i,o);a->Release();return hr;}
 HRESULT LockServer(BOOL lock)override{InterlockedExchangeAdd(&objects,lock?1:-1);return S_OK;}
};
extern "C" __declspec(dllexport) HRESULT WINAPI DllGetClassObject(REFCLSID c,REFIID i,void**o){
 if(c!=id)return CLASS_E_CLASSNOTAVAILABLE;auto f=new Factory;auto hr=f->QueryInterface(i,o);f->Release();return hr;}
extern "C" __declspec(dllexport) HRESULT WINAPI DllCanUnloadNow(){return objects?S_FALSE:S_OK;}

extern "C" void __cxa_pure_virtual(){abort();}
