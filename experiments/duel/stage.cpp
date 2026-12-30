// 3D portrait relief with skinned speech, jaw hinge and eyelid controls.
// UV is stored at rest. The depth buffer resolves silhouette folds.
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#ifdef _WIN32
#define EX __declspec(dllexport)
#else
#define EX
#endif
namespace {
constexpr int W=720,H=1280,N=W*H,S=3;
inline float sat(float v){return fminf(1,fmaxf(v,0));}
inline float smooth(float a){a=sat(a);return a*a*(3-2*a);}
inline float bell(float x){return expf(-x*x);}
inline float interp(float x,const float *v,int m){
 x=sat(x)*(m-1);int i=(int)x;return i==m-1?v[i]:v[i]+(x-i)*(v[i+1]-v[i]);
}
struct Vertex{float x,y,z,u,v;};
struct Actor{
 const unsigned char *tex,*depth;
 unsigned char *out;
 float *zbuf;
 int role;
 float time,open,round,blink,look,turn,tilt,zoom,px,py,emotion;
 float yawC,yawS,pitchC,pitchS;
 void triangle(Vertex a,Vertex b,Vertex c,bool lips){
  if(a.y>b.y){Vertex h=a;a=b;b=h;}if(b.y>c.y){Vertex h=b;b=c;c=h;}if(a.y>b.y){Vertex h=a;a=b;b=h;}
  int start=(int)fmaxf(ceilf(a.y),0),end=(int)fminf(ceilf(c.y),H);
  if(start>=end)return;
  float dx=b.x-a.x,dy=b.y-a.y,ex=c.x-a.x,ey=c.y-a.y,det=dx*ey-dy*ex;
  if(fabsf(det)<.0001f)return;
  float si=ey/det,sj=-dy/det;
  for(int y=start;y<end;y++){
   float l=a.x+(y-a.y)*ex/ey,r=y<b.y?a.x+(y-a.y)*dx/dy:b.x+(y-b.y)*(c.x-b.x)/(c.y-b.y);
   if(l>r){float h=l;l=r;r=h;}
   int x0=(int)fmaxf(0,ceilf(l)),x1=(int)fminf(W,ceilf(r));
   float i=((x0-a.x)*ey-(y-a.y)*ex)/det,j=(dx*(y-a.y)-dy*(x0-a.x))/det;
   for(int x=x0;x<x1;x++,i+=si,j+=sj){
    int index=y*W+x;
    float z=a.z+i*(b.z-a.z)+j*(c.z-a.z);
    if(z<zbuf[index])continue;
    float u=a.u+i*(b.u-a.u)+j*(c.u-a.u),v=a.v+i*(b.v-a.v)+j*(c.v-a.v);
    unsigned char* o=out+index*3;
    zbuf[index]=z;
    if(lips){
      float edge=sat((1-u*u)*3);
      float teeth=smooth((.31f-v-.11f*u*u)*24)*smooth((v-.05f)*32)*smooth((open-.12f)*4)*edge;
      float tongue=smooth((v-.58f-u*u*.34f)*9)*edge;
      float lighting=1-.36f*u*u-.23f*role;
      o[0]=(uint8_t)((17+teeth*138+tongue*34)*lighting);
      o[1]=(uint8_t)((8+teeth*171+tongue*30)*lighting);
      o[2]=(uint8_t)((38+teeth*167+tongue*104)*lighting);
    }else{
      u=fminf(W-1.01f,fmaxf(0,u));v=fminf(H-1.01f,fmaxf(0,v));
      int X=(int)u,Y=(int)v;u-=X;v-=Y;
      const unsigned char *p=tex+3*(Y*W+X);
      for(int d=0;d<3;d++){
       float A=p[d]+u*(p[d+3]-p[d]),B=p[3*W+d]+u*(p[3*W+d+3]-p[3*W+d]);
       o[d]=(uint8_t)(A+v*(B-A)+.49f);
      }
    }
   }
  }
 }
 float seam(float x){
  static const float k[]={618,616,613,610,611,615,614,618,624};
  static const float a[]={656,655,654,657,655,653,653,655,656};
  return role?interp((x-234)/108,a,9):interp((x-394)/123,k,9);
 }
 float center(){return role?288:455;}
 float width(){return role?54:61;}
 Vertex vertex(float x,float row,bool lower){
  float baseline=role?657:615;
  float v=row+(seam(x)-baseline)*bell((row-baseline)/57)*bell((x-center())/117);
  float u=x;
  if(fabsf(row-baseline)<.1f)v=seam(x);
  float D=depth[(int)fminf(H-1,v)*W+(int)fminf(W-1,x)]/255.f;
  float nx=(x-center())/width(),delta=v-seam(x);
  if(role>=2){v=row;delta=0;}
  float mask=smooth((D-.26f)*3.2f);
  float skull=mask*smooth(((role?904:884)-v)/218);
  float jaw=(lower&&role<2)?bell((x-center())/148)*smooth((210-delta)/104):0;
  float lip=role>=2?0:sat(1-nx*nx);
  float y=v+open*lip*bell(delta/51)*(lower?24:-6)+jaw*open*10*smooth(delta/37);
  x-=nx*(round*15+open*2.7f)*bell(nx*.92f)*bell(delta/38);
  float dz=round*lip*6*bell(delta/23)-jaw*open*5;
  float mid=role?325:412;
  // Memory cutaways share the projection and depth buffers. Wind follows
  // the anchored ends of the scarf. The gust reaches its loose end later.
  if(role>=2){
   mid=360;
   float gust=sinf(8*time-.027f*x+.014f*y)+.35f*sinf(17*time-.016f*x);
   float anchor=role==2 ? smooth((x-356)/100)*bell((y-584)/74) : role==4 ? smooth((y-703)/209)*bell((x-468)/89) : 0;
   x+=mask*anchor*gust*12;
   y+=mask*anchor*gust*23;
   skull=.52f+.48f*D;
   if(role==3){
     float face=bell((x-373)/149)*bell((y-335)/235);
     float drift=smooth((fabsf(x-370)-102)/70)*bell((y-326)/176);
     y+=gust*drift*8;
     x-=gust*drift*5;
     skull=face*.8f+.2f;
   }
  }
  // Lid weights are local to each eye. Lash line follows upper lid.
  if((role<2&&v>326&&v<540)||(role==3&&v>250&&v<390))for(int q=0;q<2;q++){
    float ex=role?(q?356:210):(q?543:387);
    float ey=role?(q?472:482):(q?420:405);
    float size=role?(q?43:28):(q?31:43);
    if(role==3){ex=q?443:318;ey=q?338:334;size=30;}
    float f=(x-ex)/size,limit=sat(1-f*f);
    float e=v-ey-(role?-1.4f:3)*f;
    if(fabsf(f)<1.65f){
      float top=-14*limit, bottom=13*limit;
      float w=e<top?smooth((e-top+30)/30):e<bottom?sat((bottom-e)/(bottom-top+.01f)):0;
      y+=blink*(bottom-top)*w*1.07f;
      x+=look*bell(e/13)*bell(f*2.1f)*4.1f;
      y+=bell((e+43)/19)*bell(f*.91f)*(emotion*8-5);
      y+=emotion*bell((e-26)/14)*bell(f*.72f)*-2.5f;
    }
  }
  float hair=role>=2?0:mask*sat((fabsf(x-mid)-177)/58)*smooth((965-v)/201);
  x+=hair*(9*sinf(time*5+v*.014f)+4*sinf(time*7+v*.009f));
  y-=mask*(1-skull)*8*sinf(3*time);
  float z=D*(role>=2?268:222)+dz;
  float fx=x-mid,fy=y-508,fz=z-103;
  float zx=fz*yawC-fx*yawS;
  x+=skull*(fx*(yawC-1)+fz*yawS);
  y+=skull*(fy*(pitchC-1)-zx*pitchS);
  z+=skull*(zx*pitchC+fy*pitchS-fz);
  float persp=zoom*1850/(2010-z);
  float sx=360+(x-px)*persp,sy=557+(y-py)*persp;
  // Overscan the distant sky outside the near-plane crop.
  if(u<35)sx-=smooth((35-u)/35)*118;
  if(u>685)sx+=smooth((u-685)/35)*118;
  if(row<100)sy-=smooth((100-row)/100)*200;
  if(row>1190)sy+=smooth((row-1190)/90)*180;
  return {sx,sy,z,u,v};
 }
 void render(){
  yawS=sinf(turn);yawC=cosf(turn);pitchS=sinf(tilt);pitchC=cosf(tilt);
  for(int i=0;i<N;i++)zbuf[i]=-500;
  Vertex strip[2][W/S+1],upper[W/S+1];
  int base=role?657:615;
  for(int h=0;h<=H/S+2;h++){
    int row=h*S;bool lower=row>base;
    if(lower)row-=S;
    Vertex* cur=strip[h%2];Vertex* prev=strip[1-h%2];
    for(int x=0;x<=W/S;x++){
      Vertex p=vertex(float(x*S),float(row),lower);
      cur[x]=p;
      if(x==0||h==0)continue;
      Vertex a=prev[x-1],b=prev[x],c=cur[x-1],d=cur[x];
      bool mouth=row==base&&lower;
      if(mouth){
       a.v=b.v=0;c.v=d.v=1;
       a.u=c.u=((x-1)*S-center())/width();b.u=d.u=(x*S-center())/width();
      }
      triangle(a,b,c,mouth);triangle(d,c,b,mouth);
    }
  }
 }
};
}
extern "C" EX void portrait(const unsigned char *texture,const unsigned char *depth,unsigned char *out,float *zbuf,int role,const float *v){
 Actor a={texture,depth,out,zbuf,role,v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8],v[9],v[10]};a.render();
}
