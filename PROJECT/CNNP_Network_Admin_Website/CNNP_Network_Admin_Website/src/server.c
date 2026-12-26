#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#define PORT 8080
static void sendall(SOCKET s,const char*p,int n){while(n>0){int k=send(s,p,n,0);if(k<=0)return;p+=k;n-=k;}}
static void reply(SOCKET s,const char*mime,const char*b){char h[512];int n=(int)strlen(b);snprintf(h,sizeof(h),"HTTP/1.1 200 OK\r\nContent-Type: %s\r\nContent-Length: %d\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\nCache-Control: no-store\r\n\r\n",mime,n);sendall(s,h,(int)strlen(h));sendall(s,b,n);}
static void err(SOCKET s,const char*m){char b[512];snprintf(b,sizeof(b),"{\"ok\":false,\"error\":\"%s\"}",m);reply(s,"application/json; charset=utf-8",b);}
static int validhost(const char*x){if(!x||!*x||strlen(x)>253)return 0;for(;*x;x++)if(!(isalnum((unsigned char)*x)||*x=='.'||*x=='-'||*x==':'))return 0;return 1;}
static void qval(const char*path,const char*key,char*out,size_t cap){char pat[64];snprintf(pat,sizeof(pat),"%s=",key);const char*p=strstr(path,pat);size_t i=0;out[0]=0;if(!p)return;p+=strlen(pat);while(*p&&*p!='&'&&i+1<cap){out[i++]=(*p=='%')?' ':*p;p++;}out[i]=0;}
static void command(const char*cmd,char*out,size_t cap){FILE*f=_popen(cmd,"r");size_t n=0;if(!f){snprintf(out,cap,"Could not start Windows utility.");return;}while(n+1<cap&&fgets(out+n,(int)(cap-n),f))n=strlen(out);_pclose(f);if(!n)snprintf(out,cap,"No output returned.");}
static void escapejson(const char*in,char*out,size_t cap){size_t j=0;for(size_t i=0;in[i]&&j+3<cap;i++){unsigned char c=(unsigned char)in[i];if(c=='"'||c=='\\'){out[j++]='\\';out[j++]=(char)c;}else if(c=='\n'){out[j++]='\\';out[j++]='n';}else if(c=='\r'){out[j++]='\\';out[j++]='r';}else if(c=='\t'){out[j++]='\\';out[j++]='t';}else if(c>=32)out[j++]=(char)c;}out[j]=0;}
static void output_json(SOCKET s,const char*raw){char*e=(char*)malloc(30000);char*b=(char*)malloc(31000);if(!e||!b){free(e);free(b);err(s,"Out of memory");return;}escapejson(raw,e,30000);snprintf(b,31000,"{\"ok\":true,\"output\":\"%s\"}",e);reply(s,"application/json; charset=utf-8",b);free(e);free(b);}
static void servefile(SOCKET s,const char*file,const char*mime){FILE*f=fopen(file,"rb");if(!f){reply(s,"text/plain","Website file not found. Run the program from the extracted project folder.");return;}char*b=(char*)malloc(60000);size_t n=fread(b,1,59999,f);fclose(f);b[n]=0;reply(s,mime,b);free(b);}
static void handle(SOCKET s,const char*req){char path[2048]={0};sscanf(req,"GET %2047s",path);
 if(!strcmp(path,"/")||!strncmp(path,"/index.html",11)){servefile(s,"web/index.html","text/html; charset=utf-8");return;}
 if(!strncmp(path,"/style.css",9)){servefile(s,"web/style.css","text/css; charset=utf-8");return;}
 if(!strncmp(path,"/app.js",6)){servefile(s,"web/app.js","application/javascript; charset=utf-8");return;}
 char host[256],cmd[512],raw[14000];
 if(!strncmp(path,"/api/interfaces",15)||!strcmp(path,"/api/report")){command("ipconfig",raw,sizeof(raw));output_json(s,raw);return;}
 if(!strncmp(path,"/api/ping?",10)){qval(path,"host",host,sizeof(host));if(!validhost(host)){err(s,"Enter a valid hostname or IP address.");return;}snprintf(cmd,sizeof(cmd),"ping -n 4 -w 1500 %s",host);command(cmd,raw,sizeof(raw));output_json(s,raw);return;}
 if(!strncmp(path,"/api/dns?",9)){qval(path,"host",host,sizeof(host));if(!validhost(host)){err(s,"Enter a valid domain name.");return;}snprintf(cmd,sizeof(cmd),"nslookup %s",host);command(cmd,raw,sizeof(raw));output_json(s,raw);return;}
 if(!strncmp(path,"/api/trace?",11)){qval(path,"host",host,sizeof(host));if(!validhost(host)){err(s,"Enter a valid hostname or IP address.");return;}snprintf(cmd,sizeof(cmd),"tracert -d -h 12 -w 700 %s",host);command(cmd,raw,sizeof(raw));output_json(s,raw);return;}
 if(!strncmp(path,"/api/tcp?",9)){char ps[20],msg[512];qval(path,"host",host,sizeof(host));qval(path,"port",ps,sizeof(ps));int port=atoi(ps);if(!validhost(host)||port<1||port>65535){err(s,"Enter a valid host and port from 1 to 65535.");return;}struct addrinfo hints={0},*res=NULL;hints.ai_socktype=SOCK_STREAM;hints.ai_family=AF_UNSPEC;char portstr[20];snprintf(portstr,sizeof(portstr),"%d",port);int ok=0;if(getaddrinfo(host,portstr,&hints,&res)==0){for(struct addrinfo*p=res;p;p=p->ai_next){SOCKET c=socket(p->ai_family,p->ai_socktype,p->ai_protocol);if(c==INVALID_SOCKET)continue;u_long nb=1;ioctlsocket(c,FIONBIO,&nb);int r=connect(c,p->ai_addr,(int)p->ai_addrlen);if(r==0)ok=1;else{fd_set w;FD_ZERO(&w);FD_SET(c,&w);struct timeval tv={2,0};if(select(0,NULL,&w,NULL,&tv)>0){int e=0;int z=sizeof(e);getsockopt(c,SOL_SOCKET,SO_ERROR,(char*)&e,&z);if(e==0)ok=1;}}closesocket(c);if(ok)break;}freeaddrinfo(res);}snprintf(msg,sizeof(msg),"{\"ok\":true,\"reachable\":%s,\"output\":\"TCP %s:%d is %s.\"}",ok?"true":"false",host,port,ok?"reachable":"not reachable");reply(s,"application/json; charset=utf-8",msg);return;}
 err(s,"Unknown endpoint.");}
int main(void){WSADATA w;if(WSAStartup(MAKEWORD(2,2),&w)){puts("Winsock startup failed");return 1;}SOCKET srv=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP);struct sockaddr_in a={0};a.sin_family=AF_INET;a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);a.sin_port=htons(PORT);if(srv==INVALID_SOCKET||bind(srv,(struct sockaddr*)&a,sizeof(a))==SOCKET_ERROR||listen(srv,8)==SOCKET_ERROR){printf("Cannot start on localhost:%d. Check whether port is already in use.\n",PORT);if(srv!=INVALID_SOCKET)closesocket(srv);WSACleanup();return 1;}printf("CNNP Network Administration Platform\nOpen http://localhost:%d in your browser.\nKeep this window open; Ctrl+C stops the server.\n",PORT);for(;;){SOCKET c=accept(srv,NULL,NULL);if(c==INVALID_SOCKET)continue;char req[8192];int n=recv(c,req,sizeof(req)-1,0);if(n>0){req[n]=0;handle(c,req);}closesocket(c);} }
