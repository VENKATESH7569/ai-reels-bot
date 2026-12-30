// C++17 vector animation. One SVG per line, geometry is evaluated at frame time.
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
inline double min(double a,double b){return a<b?a:b;}
inline double max(double a,double b){return a>b?a:b;}
const char *ink="#210f21",*gold="url(#g)",*light="#ffe9a7";
void path(const char*d,const char*f,const char*s="none",double w=2){
 printf("<path d='%s' fill='%s' stroke='%s' stroke-width='%.2f'/>",d,f,s,w);}
void oval(double x,double y,double a,double b,const char*c){
 printf("<ellipse cx='%.1f' cy='%.1f' rx='%.1f' ry='%.1f' fill='%s'/>",x,y,a,b,c);}
void group(double x,double y,double a=1,double b=1,double r=0){
 printf("<g transform='translate(%.2f %.2f) rotate(%.2f) scale(%.4f %.4f)'>",x,y,r,a,b);}
void end(){printf("</g>");}
void grad(const char*id,const char*a,const char*b,const char*c,int x=1){
 printf("<linearGradient id='%s' x2='%d' y2='%d'><stop stop-color='%s'/><stop offset='.54' stop-color='%s'/><stop offset='1' stop-color='%s'/></linearGradient>",id,x,1-x,a,b,c);}
double clamp1(double x){return max(0.,min(1.,x));}
double ease(double x){x=clamp1(x);return x*x*(3-2*x);}
void sky(double t,bool blue){
 printf("<svg xmlns='http://www.w3.org/2000/svg' width='720' height='1280' viewBox='0 0 720 1280' stroke-linejoin='round' stroke-linecap='round'><defs>");
 grad("g","#a7441e","#fff388","#dc701c");grad("s",blue?"#0b163d":"#4b1835",blue?"#bc5167":"#ff7632","#ffde88",0);
 grad("h",blue?"#080c22":"#210f20",blue?"#1c1e44":"#411827",blue?"#482344":"#942f22");
 grad("f",blue?"#3c2952":"#bf4931",blue?"#916284":"#f28142",blue?"#ffaa6e":"#ffcb72");
 grad("a",blue?"#08183c":"#52142a",blue?"#2d5783":"#b02728","#241329");
 grad("i",blue?"#101836":"#2e0716",blue?"#2978aa":"#bb3904",blue?"#aef9ff":"#ffdb40",0);
 printf("</defs><rect width='720' height='1280' fill='url(#s)'/>");
 oval(596,474,186,186,"#ffedaa");
 for(int i=0;i<17;i++){
 group(fmod(i*379+t*19,1290.)-345,40+42*i,1+.4*sin(i),.36);
 printf("<g opacity='.27'>");path("M-310 5 Q-66 -8 -52 -20 Q2 -80 92 -12 L365 6 L103 5 L211 17 L-121 20 L-68 10Z","#411439");end();end();}
 path("M0 728L120 656 174 673 309 597 501 702 665 625 720 658V1280H0Z","#a14340");
 path("M0 729L167 684 284 738 512 669 720 764V1280H0Z","#542337");
 for(int j=0;j<38;j++){group(j*21-13,798+34*cos(j*7),.52,.65,sin(j*8)*10);
 path("M-2 80V-90L-6 -86 0 -114 6 -86 2 -90V90Z",ink);if(j%5==1)path("M0 -90Q48 -90 123 -53L16 -44 0 -48Z","#812037");end();}
 path("M0 841H720V1280H0Z","#28142b");
}
void eye(double x,double y,double sx,double blink,double look,bool far){
 group(x,y,sx,max(.018,1-blink));
 path("M-68 -20Q-25 -33 59 9Q-5 46 -50 5Z","#ffebce",ink,3);
 path("M-58 -16Q-18 -27 55 8Q-5 4 -49 -2Z","#c08370");
 group(look,0);
 oval(0,0,23,23,ink);oval(0,1,20,20,"url(#i)");
 for(int j=0;j<13;j++){group(0,0,1,1,28*j);oval(0,15,1,3,"#eda857");end();}
 oval(0,-2,10,14,ink);oval(-9,-8,5,5,"#fffce8");oval(11,11,2,2,light);end();
 path("M-82 -35L-50 -26Q-6 -32 63 10Q-27 -25 -54 -11L-69 -13 -58 -18Z",ink);
 path("M-50 6Q-21 30 17 23 M-50 14L-38 24 M-46 22L-41 27","none",ink,2);end();
 group(x,y,sx,1,far?-1:0);
 path("M-80 -61Q-54 -65 -41 -62L-55 -69Q-17 -69 69 -3Q26 -17 -17 -38L-12 -31 -42 -48Z",ink);
 path("M-58 -32Q-32 -43 34 -11 M50 -26L63 -13","none",ink,2);end();
}
void bust(double t,double mouth,double tense,bool blue){
 const char*shade=blue?"#493056":"#a53a32";
 // Flyaway locks and shoulders rotate separately from the speaking jaw.
 for(int j=0;j<12;j++){group(-70,-123+j*29,1+(j%3)*.22,.77,15*sin(4*t+j*.72));
 path("M21 -96C-102 -45 -163 50 -304 6Q-260 37 -208 41Q-320 67 -449 -2Q-356 119 -128 96L0 168Z","url(#h)",ink,3);
 path("M-95 22Q-237 144 -412 21Q-280 131 -95 22","#c34a2d");end();}
 path("M-520 650L-501 453Q-481 344 -161 267L-122 118L120 139L151 282Q384 323 448 515L471 751Z","url(#a)",ink,7);
 path("M-151 169L-149 270L-244 298Q-136 397 42 486L222 320L124 263L119 158Z","url(#f)",ink,5);
 path("M-151 135L-153 273L-176 290L-116 278L40 454L22 368L113 232Z",shade);
 path("M-190 278Q-62 422 46 449Q163 362 171 291L205 313Q165 403 48 487Q-98 433 -207 294Z",gold,ink,4);
 for(int j=-1;j<2;j+=2){group(0,0,j,1);
 path("M135 638Q195 332 321 295Q454 313 503 451L421 457Q351 358 216 571Z",gold,ink,5);
 path("M214 482Q313 293 451 401Q326 267 214 482","#902521");
 for(int i=0;i<6;i++)oval(212+i*29,458-i*33+i*i*3.2,8,9,light);end();}
 group(45,487,1,1,45);path("M-43 -43H43V43H-43Z",gold,ink,5);oval(0,0,27,27,blue?"#0db8dd":"#b20e35");end();
 group(0,4*sin(4*t)+5*mouth,1,1,2.4*sin(2.9*t)+1.7*mouth-1.8*tense);
 if(blue)for(int j=0;j<6;j++){
 group(-176,-50+j*47,1,1,15*sin(t*3+j*.35));
 path("M58 -136Q-98 -125 -80 82C-72 154 -248 126 -319 294C-191 181 -137 306 -91 213Q-124 322 -298 377C-63 355 99 158 58 -136","url(#h)",ink,3);
 path("M-86 128Q-275 187 -281 263Q-236 211 -86 128","#c54c2e");end();}
 oval(-4,-76,245,283,"url(#h)");
 group(0,0,1,1+.025*mouth);
 path("M-179 -87Q-126 -239 79 -239Q209 -190 204 -36L193 71L158 193L67 273L41 279L-100 196L-177 89Z","url(#f)",ink,5);
 path("M-175 -101L-82 -159L-127 46L-99 148L44 268L-113 189L-169 95Z",shade);
 path("M-135 92L-53 119L-9 108L-46 123L-108 105Z M-96 -31L-54 -64L50 -10L-54 -32Z",shade);
 path("M-151 40Q-244 -68 -216 82Q-181 160 -143 139L-118 124Z","url(#f)",ink,4);
 path("M-174 102Q-230 -2 -174 44L-149 74L-179 69L-157 98Z",shade,ink,2);
 group(-170,135,1,1,10*sin(4*t));oval(0,20,19,32,ink);oval(0,20,16,29,gold);oval(0,21,8,20,shade);
 path("M0 41L16 71L0 98L-16 71Z",gold,ink,3);end();
 path("M76 11L97 87L117 100L76 117L90 100Z",shade);
 path("M88 42L95 87L114 100L91 107 M49 105L63 112","none",ink,3);
 path("M12 194Q53 203 99 188L52 213Z",shade);
 group(51,161,1,1);
 double m=mouth*38;
 printf("<path d='M-64 0 Q-22 %.1f 5 -4L56 -3Q0 %.2f -64 0Z' fill='#410e20' stroke='#230d1c' stroke-width='4'/>",-9-m*.46,6+m*1.48);
 if(m>6){printf("<path d='M-53 0Q-13 %.1f 49 -3Q10 5 -53 0' fill='#fff2d3'/>",-m*.44-6);if(m>16)oval(-3,m*.43,23,m*.16,"#ce554f");}end();end();
 double blink=pow(max(0.,cos(2.2*t+.5)),195);
 eye(-28,16,1,blink,10+3*sin(t*3),false);eye(147,9,-.74,blink,-7,true);
 path("M45 -8L54 10L44 0 M54 -21L60 -8 M-96 52L-68 71 M-105 54L-79 76 M159 42L183 31","none",ink,1.6);
 if(blue)path("M22 -121Q34 -38 65 -35Q89 -48 96 -135L79 -117Q66 -31 53 -78L41 -133Z","#ffe8bd");
 path("M61 -132L74 -74L63 -39L52 -78Z","#c41827");
 for(int j=0;j<8;j++){
 group(-170+j*44,-199+abs(j-4)*7,1,1,-36+j*9+5*sin(t*3+j));
 path("M-77 40Q-82 -191 112 -177Q54 -164 35 -132Q112 -168 146 -102Q24 -143 -27 66Z","url(#h)",ink,4);
 path("M-68 -16Q-44 -133 76 -164Q-19 -134 -68 -16","#df6537");end();}
 path("M-174 -167Q12 -121 193 -196L194 -153Q-40 -68 -174 -123Z",gold,ink,4);
 for(int j=-3;j<=2;j++)oval(48+43*j,-144-3*j*j-6*j,7,7,"#783029");
 group(56,-154);if(!blue)for(int i=0;i<11;i++){group(0,0,1,1,i*32.73);path("M-10 -23L0 -64L11 -25Z",gold,ink,2);end();}path("M-42 4L0 -68L42 4L0 46Z",gold,ink,4);oval(0,-1,18,27,blue?"#0d758c":"#a00829");oval(-6,-10,5,8,light);end();
 group(-123,-171,1,1,3*sin(5*t));
 path("M-20 -63Q133 -61 68 67Q64 19 28 14Q71 85 -23 157Q39 53 -41 31L-57 181L-121 115Z","url(#h)",ink,3);
 path("M-48 -26Q23 3 1 85Q12 14 -48 -26","#fa8444");end();
 end();
}
void arrow(double x,double y,double scale){
 group(x,y,scale,1);
 path("M0 0L-78 -20L-56 -6H-363L-435 -24L-414 0L-435 24L-363 6H-56L-78 20Z",gold,ink,4);
 for(int i=0;i<16;i++)oval(-42-i*41,8*sin(i),13+i*2,1.3,light);
 end();
}
void frame(double t,int k,double u,double open,double mood){
 bool blue=k%2;
 sky(t,blue);
 if(k<6){
  double sign=blue?-1:1,scale=.95+.14*ease(u);
  if(k==2||k==5)scale=1.32+.12*u;
  if(k==0&&u<.24)scale=2.5-.6*u;
  if(k==3&&u>.7)scale=1.68;
  if(k==4)scale=.96-.11*u;
  group(360-sign*(47+19*sin(t)+35*(scale-1)),512+6*cos(3*t)+9*open,sign*scale,scale,sign*1.3*sin(t));
  bust(t,open,mood,blue);end();
  if(k==4||k==1){
   group(372,551,sign,1,-5+5*u);
   path("M140 -731Q470 -483 298 -180Q232 -24 290 57Q479 480 164 746L215 641Q405 419 263 91L231 43L240 -106Q405 -496 140 -731",gold,ink,6);
   path("M240 -718L190 777","none",light,3);end();
  }
 }else if(k==7){
  double release=ease((u-.63)*5);
  group(360+52*u,606-33*u,1.06+.2*u,1.06+.2*u,-13-9*u);
  path("M-500 -66L-82 -58L-102 73L-486 134Z","url(#a)",ink,6);
  path("M-206 -73L-118 -68L-118 93L-194 100Z",gold,ink,5);
  path("M45 -811Q348 -357 126 -42L121 87Q310 403 72 671L123 498Q202 248 92 112L79 -62Q244 -301 45 -811Z",gold,ink,6);
  group(-95-135*release-49*u*(1-release),0);
  path("M-42 -63 Q19 -114 80 -86 L95 -39 L68 26 L58 77 L-23 89 L-64 41Z","url(#f)",ink,5);
  for(int i=0;i<3;i++){group(-12,54-29*i,1,1,-9);path("M-31 -3Q33 -27 82 -13Q97 11 71 18L-18 22Z","url(#f)",ink,4);end();}
  path("M-17 -74Q58 -80 84 -35Q82 -9 49 -19L18 -32L-13 -5","url(#f)",ink,4);end();
  printf("<path d='M42 -790L%.1f -27L61 683' fill='none' stroke='#ffd688' stroke-width='3'/>",-86+178*release-49*u*(1-release));
  arrow(302-49*u*(1-release)+release*612,-27,.94);end();
 }else{
  double a=ease(u*1.55),b=ease((u-.61)*2.7);
  group(360,594,1,1,-13);
  for(int i=0;i<84;i++){double x=fmod(i*591+1200*t,1260.)-690;oval(x,540*sin(i*9.3),30+i,1,light);}
  arrow(-601*(1-a),0,1);arrow(601*(1-a),0,-1);
  if(b>0){for(int i=0;i<42;i++){group(0,0,1,1,i*137);oval(b*(180+11*i),0,118*b,3,light);end();}
  oval(0,0,113*b,119*b,light);}end();
 }
 for(int i=1;i<56;i++)oval(fmod(i*131+t*86,790.)-38,1280-fmod(i*491+t*(45+i),1280.),1+(i%3),1+i%5,light);
 puts("</svg>");
}
int main(){double t,u,m,a;int k;while(scanf("%lf%d%lf%lf%lf",&t,&k,&u,&m,&a)==5)frame(t,k,u,m,a);}

