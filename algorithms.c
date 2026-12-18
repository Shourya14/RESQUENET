/* RESQNET C11 engine. Whitespace protocol is generated/validated by c_engine.py.
   Each invocation operates on a dashboard snapshot. No hidden persistent state. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define MAX 2048
#define V 2048
#define INF 1e100
#define HASH 4099
typedef struct {int id,score; char key[96]; double f[5];} Incident;
static Incident inc[MAX];
static int count,order[MAX],sorted[MAX],table[HASH],left[MAX],right[MAX];
static double graph[V][V];
static int nodes;
static int before(int a,int b){return inc[a].score>inc[b].score || (inc[a].score==inc[b].score && inc[a].id<inc[b].id);}
static void quicksort(int lo,int hi){
 if(lo>=hi)return;
 int pivot=order[(lo+hi)/2],i=lo,j=hi;
 while(i<=j){while(before(order[i],pivot))i++;while(before(pivot,order[j]))j--;if(i<=j){int t=order[i];order[i++]=order[j];order[j--]=t;}}
 if(lo<j)quicksort(lo,j);
 if(i<hi)quicksort(i,hi);
}
static void inorder(int r,int *p){if(r<0)return;inorder(left[r],p);sorted[(*p)++]=r;inorder(right[r],p);}
static unsigned hashkey(const char *s){unsigned h=5381;while(*s)h=h*33+(unsigned char)*s++;return h%HASH;}
static void ranking(void){
 if(scanf("%d",&count)!=1||count<0||count>MAX)exit(2);
 for(int i=0;i<HASH;i++)table[i]=-1;
 for(int i=0;i<count;i++){
  double severity,people;int sources,verified,image;
  if(scanf("%d%95s%lf%lf%d%d%d",&inc[i].id,inc[i].key,&severity,&people,&sources,&verified,&image)!=7)exit(2);
  inc[i].f[0]=severity*8;inc[i].f[1]=fmin(20,people/5);inc[i].f[2]=fmin(15,fmax(0,(sources-1)*5));inc[i].f[3]=verified?15:0;inc[i].f[4]=image?10:0;
  double total=0;for(int j=0;j<5;j++)total+=inc[i].f[j];inc[i].score=(int)floor(total+0.5);order[i]=i;
  unsigned h=hashkey(inc[i].key);while(table[h]!=-1)h=(h+1)%HASH;table[h]=i;
  left[i]=right[i]=-1;
  if(i){int r=0;for(;;){int *branch=strcmp(inc[i].key,inc[r].key)<0?&left[r]:&right[r];if(*branch<0){*branch=i;break;}r=*branch;}}
 }
 quicksort(0,count-1);int p=0;if(count)inorder(0,&p);
 printf("{\"ranked\":[");
 for(int j=0;j<count;j++){int i=order[j];printf("%s{\"index\":%d,\"score\":%d,\"factors\":[",j?",":"",inc[i].id,inc[i].score);for(int k=0;k<5;k++)printf("%s%.8g",k?",":"",inc[i].f[k]);printf("]}");}
 char target[96]; if(scanf("%95s",target)!=1)exit(2);
 unsigned h=hashkey(target);while(table[h]!=-1&&strcmp(inc[table[h]].key,target)!=0)h=(h+1)%HASH;
 int hash=table[h]<0?-1:inc[table[h]].id,lo=0,hi=count-1,binary=-1;
 while(lo<=hi){int mid=(lo+hi)/2,cmp=strcmp(inc[sorted[mid]].key,target);if(cmp==0){binary=inc[sorted[mid]].id;break;}if(cmp<0)lo=mid+1;else hi=mid-1;}
 printf("],\"hashLookup\":%d,\"binaryLookup\":%d,\"bstOrder\":[",hash,binary);
 for(int i=0;i<count;i++)printf("%s%d",i?",":"",inc[sorted[i]].id);
 printf("]}");
}
static void readgraph(void){
 int edges;if(scanf("%d%d",&nodes,&edges)!=2||nodes<1||nodes>V||edges<0||edges>16384)exit(2);
 for(int i=0;i<nodes;i++)for(int j=0;j<nodes;j++)graph[i][j]=i==j?0:INF;
 for(int i=0;i<edges;i++){int u,v;double w;if(scanf("%d%d%lf",&u,&v,&w)!=3||u<0||v<0||u>=nodes||v>=nodes||w<0||!isfinite(w))exit(2);if(w<graph[u][v])graph[u][v]=graph[v][u]=w;}
}
static double route(int start,int end,int *path,int *len){
 double dist[V];int prev[V],used[V]={0};*len=0;
 if(start<0||end<0||start>=nodes||end>=nodes)exit(2);
 for(int i=0;i<nodes;i++){dist[i]=INF;prev[i]=-1;}dist[start]=0;
 for(int k=0;k<nodes;k++){int u=-1;for(int i=0;i<nodes;i++)if(!used[i]&&(u<0||dist[i]<dist[u]))u=i;if(u<0||dist[u]>=INF)break;used[u]=1;if(u==end)break;for(int v=0;v<nodes;v++)if(!used[v]&&dist[u]+graph[u][v]<dist[v]){dist[v]=dist[u]+graph[u][v];prev[v]=u;}}
 if(dist[end]>=INF)return INF;
 int rev[V],n=0;for(int v=end;v!=-1;v=prev[v])rev[n++]=v;while(n)path[(*len)++]=rev[--n];return dist[end];
}
static void print_route(double d,int *p,int n){if(d>=INF){printf("null");return;}printf("{\"distKm\":%.10g,\"path\":[",d);for(int i=0;i<n;i++)printf("%s%d",i?",":"",p[i]);printf("]}");}
typedef struct Resource {int id,node;struct Resource *next;} Resource;
static void select_resource(void){
 readgraph();int destination,n;if(scanf("%d%d",&destination,&n)!=2||n<0||n>MAX)exit(2);
 Resource *head=NULL,**tail=&head;
 for(int i=0;i<n;i++){Resource *r=malloc(sizeof(*r));if(!r)exit(2);if(scanf("%d%d",&r->id,&r->node)!=2)exit(2);r->next=NULL;*tail=r;tail=&r->next;}
 int chosen=-1,bestpath[V],bestlen=0;double best=INF;
 for(Resource *r=head;r;r=r->next){int p[V],len;double d=route(r->node,destination,p,&len);if(d<best){best=d;chosen=r->id;bestlen=len;memcpy(bestpath,p,len*sizeof(int));}}
 printf("{\"index\":%d,\"route\":",chosen);print_route(best,bestpath,bestlen);printf("}");
 while(head){Resource *next=head->next;free(head);head=next;}
}
int main(void){char cmd[20];if(scanf("%19s",cmd)!=1)return 2;
 if(!strcmp(cmd,"RANK"))ranking();
 else if(!strcmp(cmd,"ROUTE")){readgraph();int s,e,p[V],n;if(scanf("%d%d",&s,&e)!=2)return 2;double d=route(s,e,p,&n);print_route(d,p,n);}
 else if(!strcmp(cmd,"SELECT"))select_resource();
 else if(!strcmp(cmd,"HISTORY")){int n,stack[MAX],top=0;if(scanf("%d",&n)!=1||n<0||n>MAX)return 2;for(int i=0;i<n;i++){if(scanf("%d",&stack[top++])!=1)return 2;}printf("[");int first=1;while(top){printf("%s%d",first?"":",",stack[--top]);first=0;}printf("]");}
 else if(!strcmp(cmd,"STATIONS")){int n,k;if(scanf("%d%d",&n,&k)!=2||n<1||n>V||k<0||k>MAX)return 2;
  Resource *head=NULL,*tail=NULL;for(int i=0;i<n;i++){Resource *r=malloc(sizeof(*r));if(!r)return 2;r->node=i;r->next=NULL;if(tail)tail->next=r;else head=r;tail=r;}tail->next=head;
  Resource *cursor=head;printf("[");for(int i=0;i<k;i++){printf("%s%d",i?",":"",cursor->node);cursor=cursor->next;}printf("]");tail->next=NULL;while(head){Resource *next=head->next;free(head);head=next;}
 }
 else return 2;
 return 0;
}
