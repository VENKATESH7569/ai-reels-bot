// Free-flight and impact shot. Sample trajectories in camera space including
// roll, angular velocity, drag and gravity on the burning fragments.
#include <math.h>
#include <stdint.h>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
namespace {
constexpr int W=720,H=1280;
inline float clamp(float x){return fmaxf(0,fminf(1,x));}
inline float sq(float x){return x*x;}
inline float rand1(int i){
 uint32_t x=uint32_t(i)*0x456a321du+17u;
 x^=x>>16;x*=0x9617623u;x^=x>>17;
 return (x&65535)/65535.f;
}
struct Canvas{
 unsigned char *image;
 void add(int x,int y,float intensity,float temp){
   if((unsigned)x>=W||(unsigned)y>=H||intensity<=0)return;
   auto p=image+3*(W*y+x);
   p[0]=(uint8_t)fminf(255,p[0]+intensity*(60+195*temp));
   p[1]=(uint8_t)fminf(255,p[1]+intensity*(168+60*temp));
   p[2]=(uint8_t)fminf(255,p[2]+intensity*(255-142*temp));
 }
 void streak(float x,float y,float dx,float dy,float bright,float temp){
   int n=(int)fmaxf(2,fmaxf(fabsf(dx),fabsf(dy)));
   for(int j=0;j<=n;j++){
     float a=float(j)/n;
     int tx=int(x-a*dx),ty=int(y-a*dy);
     float l=bright*(1-a);
     add(tx,ty,l,temp);add(tx,ty+1,l*.51f,temp);add(tx,ty-1,l*.54f,temp);
     add(tx+1,ty,l*.35f,temp);
   }
 }
 void arrow(float x0,float y0,int sign,float angle,float scale,float roll){
  // Rotating beveled broadhead and a bound shaft in perspective
  float c=cosf(angle),s=sinf(angle);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
    float a=sign*(x-x0)/scale,b=(y-y0)/scale;
    float u=c*a+s*b,v=c*b-s*a;
    if(u<0||u>690)continue;
    float f=u/112,edge=1.5f+25*f;
    bool blade=u<112 && (u<78 || fabsf(v)>(u-78)*.61f);
    float r=blade?edge:u<140?10:u<170?8:5;
    if(u>490 && u<598)r+=21*clamp((u-490)/67);
    float d=fabsf(v);
    if(d>r+11)continue;
    if(d>r){add(x,y,.24f*clamp(1-(d-r)/11),sign>0?1:0);continue;}
    float glow=.5f+.45f*cosf(roll+u*.02f);
    float h=(v<0?.5f:.13f)+.24f*glow;
    if(blade){
      h=fabsf(v)<1.7f?.88f:h;
      if(d>edge*.76f)h=.78f+.22f*glow;
      if(fabsf(v)<edge*.5f && u>42)h*=.55f;
    }else{
      h=.23f+.42f*(1-d/r);
      if(u<171)h*=1+.48f*cosf(u*1.44f);
      else if(u<490)h*=.66f;
    }
    if(d>r-.97f)h=.055f;
    auto p=image+3*(W*y+x);
    p[0]=uint8_t(fminf(255,25+h*(sign>0?207:115)));
    p[1]=uint8_t(fminf(255,10+h*(sign>0?195:166)));
    p[2]=uint8_t(fminf(255,21+h*(sign>0?114:248)));
  }
 }
};
}
API void clash(unsigned char *image,float frame){
 Canvas v{image};
 float t=(frame-33)/24.f;
 float q=fmaxf(t,0);
 float sep=t<0?337*powf(-t,1.09f):480*t;
 for(int sign=-1;sign<=1;sign+=2){
    float a=sign<0?.24f:-.24f;
    float x=360+sign*sep,y=595+sep*sinf(a)+550*q*q;
    float ang=a+q*(sign<0?3.6f:-3.1f);
    float scale=1.25f+1.1f*clamp(-t);
    v.arrow(x,y,sign,ang,scale,t*14);
    for(int k=0;k<70;k++){
       float d=rand1(k)*735;
       float jitter=(rand1(k+184)-.5f)*d*.28f;
       v.streak(x+sign*d,y+sinf(ang)*d+jitter,sign*(-42),-42*sinf(ang),.71f,sign>0?1:0);
    }
 }
 if(t<0)return;
 float radius=480*(1-expf(-q*5));
 for(int i=0;i<420;i++){
   float a=rand1(i)*6.283185f;
   float speed=160+1460*rand1(i+780);
   float d=speed*(1-expf(-q*2.3f))*.44f;
   float x=cosf(a)*d,y=sinf(a)*d+380*q*q;
   v.streak(360+x,595+y,x*.18f,y*.18f+23*q,2*clamp(1-1.14f*t)*rand1(i+567),rand1(i+904));
 }
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   float l=sqrtf(sq(x-360)+sq(y-595));
   float light=2.4f*expf(-8*q)*clamp(1-l/383)+.8f*expf(-q*4)*clamp(1-fabsf(l-radius)/10);
   light+=expf(-q*6)*clamp(1-fabsf(y-595.f)/19);
   v.add(x,y,light,.4f);
 }
}

// Side lighting and moving shadow from the character's sash; no face replacement.
API void shade(unsigned char *im,float t,int side,float breath){
 for(int y=0;y<H;y++){
  float beam=257*sinf(t*1.38f+y*.0021f)+159+43*sinf(t*3.1f-y*.005f);
  float strength=.48f+.17f*sinf(t*6)+.21f*breath;
  for(int x=0;x<W;x++){
    auto p=im+3*(y*W+x);
    float edge=(side?x:W-x);
    float light=sq(clamp(1-edge/475))*strength;
    float v=clamp(1-fabsf(edge-beam)/180);
    float occlusion=.09f*sq(v)+.1f*clamp((y-860)/332.f);
    float base=1-occlusion;
    p[0]=(uint8_t)fminf(255,base*p[0]+light*(side?16:4));
    p[1]=(uint8_t)fminf(255,base*p[1]+light*14);
    p[2]=(uint8_t)fminf(255,base*p[2]+light*31);
  }
 }
}
