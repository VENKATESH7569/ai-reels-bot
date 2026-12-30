using System;
using System.IO;
using System.Threading.Tasks;

struct V{
 public double x,y,z;
 public V(double a,double b,double c){x=a;y=b;z=c;}
 public static V operator +(V a,V b){return new V(a.x+b.x,a.y+b.y,a.z+b.z);}
 public static V operator -(V a,V b){return new V(a.x-b.x,a.y-b.y,a.z-b.z);}
 public static V operator *(V a,double b){return new V(a.x*b,a.y*b,a.z*b);}
 public double dot(V b){return x*b.x+y*b.y+z*b.z;}
 public V cross(V b){return new V(y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x);}
 public double len(){return Math.Sqrt(dot(this));}
 public V unit(){return this*(1/Math.Max(.000001,len()));}
}
class Film{
 const int W=432,H=768,N=W*H;
 const int gold=0xffb943,lit=0xffec95,iron=0x45445e,ink=0x24162e,red=0xe32638,skin=0xd77a4e,blue=0x165178;
 static V X=new V(1,0,0),Y=new V(0,1,0),Z=new V(0,0,1),sun=new V(-.6,.7,.37);
 double[] dep=new double[N];int[] pix=new int[N];byte[] buf=new byte[N*3];
 V cam,rgt,up,dir; double t,u,tm; int shot;
 static double[] cuts={0,3.067,6,15.233,23.433,31.533,39.767,48.267,57.133,65.5,75.96};
 static double sat(double a){return Math.Min(1,Math.Max(0,a));}
 static double ease(double a){a=sat(a);return a*a*(3-2*a);}
 static int mix(int a,int b,double f){int k=(int)(sat(f)*256);return (((((a&0xff00ff)*(256-k)+(b&0xff00ff)*k)>>8)&0xff00ff)|((((a&65280)*(256-k)+(b&65280)*k)>>8)&65280));}
 static V ring(V a,V b,double q){return a*Math.Cos(q)+b*Math.Sin(q);}
 V project(V a){V v=a-cam;double z=dir.dot(v);return new V(W*.5+800*rgt.dot(v)/z,H*.47-800*up.dot(v)/z,z);}
 void tri(V a,V b,V c,int color){
  V n=(b-a).cross(c-a).unit(); if(n.dot(dir)>0)n=n*(-1);
  double f=n.dot(sun); int col=f<-.15?mix(color,0x200e39,.55):f<.28?mix(color,0x451039,.3):f>.78?mix(color,0xffe28c,.22):color;
  if(Math.Abs(n.dot(dir))<.23 && n.x<0)col=mix(col,0xffbd51,.56);
  a=project(a);b=project(b);c=project(c);
  if(a.z<.1||b.z<.1||c.z<.1)return;
  V h;if(a.y>b.y){h=a;a=b;b=h;}if(b.y>c.y){h=c;c=b;b=h;}if(a.y>b.y){h=a;a=b;b=h;}
  int end=Math.Min(H,(int)Math.Ceiling(c.y));for(int y=Math.Max(0,(int)Math.Ceiling(a.y));y<end;y++){
   V l=a+(c-a)*((y-a.y)/(c.y-a.y)),r=y<b.y?a+(b-a)*((y-a.y)/(b.y-a.y)):b+(c-b)*((y-b.y)/(c.y-b.y));
   if(l.x>r.x){h=l;l=r;r=h;}
   int start=Math.Max(0,(int)Math.Ceiling(l.x)),stop=Math.Min(W,(int)Math.Ceiling(r.x));if(start>=stop)continue;
   double dz=(r.z-l.z)/(r.x-l.x),z=l.z+(start-l.x)*dz;
   for(int i=y*W+start,j=y*W+stop;i<j;i++,z+=dz)if(z<dep[i]){pix[i]=col;dep[i]=z;}
  }
 }
 void quad(V a,V b,V c,V d,int k){tri(a,b,c,k);tri(c,d,a,k);}
 void rod(V a,V b,double r,double s,int color,int m=8,double flat=1){
  V n=(b-a).unit(),x=n.cross(Math.Abs(n.z)<.94?Z:X).unit(),z=x.cross(n)*flat,last=x;
  for(int i=1;i<=m;i++){V q=ring(x,z,i*2*Math.PI/m);quad(a+last*r,a+q*r,b+q*s,b+last*s,color);
  if(s>0)tri(b,b+last*s,b+q*s,color);if(r>0)tri(a,a+q*r,a+last*r,color);last=q;}
 }
 void line(V a,V b,double r,int col){rod(a,b,r,r,col,5);}
 void orb(V a,double x,double y,double z,int k,int m=10){
  for(int j=-2;j<2;j++){double b=j*Math.PI/4,c=b+Math.PI/4;rod(a+Y*(y*Math.Sin(b)),a+Y*(y*Math.Sin(c)),x*Math.Cos(b),x*Math.Cos(c),k,m,z/x);}
 }
 void wheel(V p,V x,V y,double R,double spin,double burst){
  for(int i=0;i<24;i++){
   double angle=spin+i*Math.PI/12;V d=ring(x,y,angle),e=ring(x,y,angle+Math.PI/12);
   V o=p+d*(burst*(1.2+.45*Math.Sin(i*34)))+Z*(burst*Math.Cos(i*6))+Y*(burst*(.7-burst));
   V a=o+d*R,b=o+e*R;
   line(a,b,.041,0x7f3520);line(o+d*(R-.036),o+e*(R-.036),.013,gold);
   if(i%2==0){line(o,a,.023,0xa45423);orb(a,.023,.023,.025,lit,5);}
  }if(burst>.01)p=p+X*burst-Y*(burst*burst);
  V n=x.cross(y);rod(p-n*.09,p+n*.09,.103,.103,gold);rod(p+n*.09,p+n*.115,.066,.05,ink);
 }
 V joint(V a,V b,V pole,double len){
  V d=(b-a).unit();V perp=(pole-d*pole.dot(d)).unit();
  return (a+b)*.5+perp*Math.Sqrt(Math.Max(0,len*len-(b-a).dot(b-a)*.25));
 }
 void face(V p,double yaw){
  V F=ring(Z,X,yaw),R=ring(X,Z,-yaw);
  orb(p,.221,.265,.213,skin,16);
  orb(p+Y*.087-F*.05,.26,.254,.238,ink,14);
  for(int i=-5;i<=5;i++){
   double q=i*.41;V a=ring(F,R,q);
   rod(p+a*.16+Y*.193,p+a*(.31+.03*Math.Cos(i*6))+Y*(.35-.043*Math.Abs(i)+.025*Math.Sin(9*t+i))-R*.073,.109,0,0x28182f,6);
   if(Math.Abs(i)>2)rod(p+a*.19+Y*.14,p+a*.289-Y*(.17+.06*Math.Sin(i*4+t*6)),.081,0,ink);
  }
  for(int j=-1;j<=1;j+=2){
   V S=R*j;V ear=p+S*.212;
   orb(ear,.043,.063,.047,skin);orb(ear-Y*.075+F*.029,.028,.056,.03,gold);
   V a=p+S*.021+F*.219-Y*.028,b=p+S*.156+F*.151+Y*.008,c=p+S*.091+F*.209-Y*.055;
   tri(a,b,c,0xfff4db);line(a,b,.012,ink);
   V iris=p+S*.079+F*.209-Y*.021;orb(iris,.021,.032,.02,ink);orb(iris+F*.018+Y*.01,.007,.008,.008,0xffeeee,6);
   line(a+Y*.036,b+Y*.052,.014,ink);
   line(p+Y*.128+F*.208,ear+Y*.11,.031,gold);
   tri(ear+Y*.11,p+S*.178+Y*.249+F*.13,p+Y*.126+F*.22,gold);
  }
  V tip=p+F*.251-Y*.084;
  tri(p+F*.22,tip,p-F*.0+F*.19-Y*.093+R*.038,0xa34a33);
  line(p+F*.186-Y*.143-R*.048,p+F*.186-Y*.14+R*.048,.006,0x631f2b);
  line(p+F*.218+Y*.069,p+F*.222+Y*.119,.012,red);
  orb(p+F*.227+Y*.151,.041,.059,.039,gold);
  orb(p+F*.251+Y*.151,.024,.038,.022,red);
 }
 void hero(){
  shadow(Y*(-.021),.786);double run=(shot==7||shot==9&&u<.44)?1:0,phase=t*11;
  double kneel=shot==9?ease((u-.4)*4):0,lift=shot==6?ease((u-.17)*1.65):1;
  double crouch=.48*(1-lift)+.49*kneel;
  double sway=.04*Math.Sin(t*4)+run*.07*Math.Abs(Math.Sin(phase));
  V hip=Y*(.91+sway-crouch),chest=hip+Y*.546+Z*(.11*(1-lift)+.04*Math.Sin(3*t)),head=chest+Y*.425+Z*.038;
  rod(hip-Y*.18,hip+Y*.15,.32,.181,red,12,.63);
  rod(hip, chest,.179,.324,blue,12,.68);
  rod(chest,chest+Y*.112,.323,.127,blue,12,.67);
  rod(chest,chest+Y*.27,.118,.112,skin);
  rod(hip,hip+Y*.1,.229,.222,gold,12,.75);
  orb(hip+Z*.18+Y*.056,.069,.066,.04,red);
  for(int i=0;i<4;i++)rod(chest-Y*(.107+i*.091),chest-Y*(.09+i*.091),.311-.024*i,.304-.024*i,gold,12,.73);
  for(int j=-1;j<=1;j+=2){
   V a=hip+X*(j*.139),b=new V(j*(.29+.12*(1-lift)),.1+run*.26*Math.Max(0,j*Math.Cos(phase)),j*(.21+run*.42*Math.Sin(phase)));
   if(j<0)b=b-Z*(kneel*.52);
   V k=joint(a,b,Z+X*(.29*j),.466);
   if(j<0)k=k*(1-kneel)+(Y*.12-X*.22)*kneel;
   rod(a,k,.158,.091,0xe95818,10);rod(k,b,.113,.077,0xb83226);
   orb(k,.115,.122,.12,gold);
   orb(b+Z*.055,.101,.096,.19,ink);
   line(b+Y*.06,b+Y*.1,.092,gold);
   for(int m=0;m<2;m++){
    V last=chest+Y*.126;
    for(int i=1;i<20;i++){
     double f=i/19.0;
     V h=chest+Y*(.13+f*(.1+Math.Sin(i*.44-t*6+m)*.19-.46*f))+X*(j*f*(.86+.34*m))-Z*(1.23*f);
     quad(last,last-Y*(.107-.06*f),h-Y*(.107-.06*f),h,m==0?red:0xfd7113);last=h;
    }
   }
   line(chest+X*(j*.23)+Y*.063+Z*.112,chest-Y*.15+Z*.233,.021,gold);
  }
  orb(chest+Z*.229-Y*.112,.073,.089,.035,gold);orb(chest+Z*.259-Y*.112,.044,.058,.02,0x0dd6cc);
  face(head,.34*Math.Sin(t*2)-.15);
  V center=Y*(.59+lift*2.14)+Z*(.68-.46*lift+.36*Math.Sin(Math.PI*lift)),wx=X,wy=Y;
  if(shot==7){center=chest+Z*.705+X*(.24*Math.Sin(t*5));wy=ring(Y,Z,.86+.46*Math.Sin(t*4));wx=ring(X,wy,.29*Math.Sin(t*5));wy=wy-wx*wy.dot(wx);wy=wy.unit();}
  if(shot==8)center=chest+Z*.65+Y*.39;
  double explode=shot==8?ease((u-.37)*2.2)*2.3:0;
  for(int j=-1;j<=1;j+=2){
    V a=chest+X*(j*.34),b=a+X*(j*.11)+Z*.23-Y*(.59+.055*Math.Sin(t*5+j));
    if(shot>=6&&shot<=8){
     V grip=center+wx*(j*.43)-wy*.41;
     if(shot==6)grip=grip+wy*((1-lift)*.66);
     b=grip*(1-sat(explode))+b*sat(explode);
    }
    if(shot==3||shot==1)b=j>0?chest+Z*.794+X*.22:chest-X*.24+Z*(.16+.52*Math.Pow(sat(Math.Sin(t*5)),6))+Y*.151;
    if(shot==5||shot==9)b=a+X*(j*.173)+Z*.46+Y*(.46*Math.Sin(4*t+j)-.18-kneel*.33);
    if(shot==4)b+=Y*(.24+.11*Math.Sin(t*2))+Z*.26;
    V elbow=joint(a,b,new V(j,-.83,-.38),.413);
    rod(a,elbow,.104,.081,skin);
    orb(a+Y*.04,.165,.132,.173,gold);orb(a+Y*.086,.135,.11,.149,blue);
    rod(elbow,b,.091,.06,skin);rod(elbow*.74+b*.26,b,.096,.07,blue);
    rod(b*.87+elbow*.13,b,.084,.082,gold);orb(b,.085,.092,.082,skin);
    if(j==1&&(shot==3||shot==1||shot==4)){
     for(int k=-1;k<=1;k+=2){
      V last=b;
      for(int i=1;i<=9;i++){double h=i/9.0;V e=b+Y*(k*.79*h)-Z*(h*h*.33);
       if(shot==4&&k==1&&i>3)break;
       line(last,e,.024,i%3==0?lit:gold);last=e;}
      if(shot!=4)line(last,chest-X*.24+Z*(.16+.52*Math.Pow(sat(Math.Sin(t*5)),6))+Y*.151,.006,lit);
     }
    }
    if(shot==5&&j<0){rod(b,b+Z*.109,.33,.23,iron,16);rod(b+Z*.11,b+Z*.133,.122,.091,gold);line(b+Y*.32+Z*.01,b+Z*.14,.012,ink);}
    if(shot==5&&j==1){V d=ring(Y,X,.6*Math.Sin(4*t));line(b,b+d*.23,.038,gold);line(b-X*.142+d*.163,b+X*.142+d*.163,.028,gold);
    rod(b+d*.21,b+d*(.23+.69*(1-ease((u-.4)*6))),.068,.015,0xbcdce4,5);}
    if(shot==9&&j==1){V d=ring(Y,X,.78*Math.Sin(4*t)*(1-kneel)+.27);line(b-d*.24,b+d*.64,.034,gold);orb(b+d*.7,.18,.195,.18,iron);rod(b+d*.66,b+d*.73,.192,.192,gold,12);}
  }
  if(shot>=6&&shot<=8)wheel(center,wx,wy,.60,shot==7?t*6:tm*.21,explode);
  if(shot==4)wheel(new V(-.81,.51,-.46),X,Y,.51,0,0);
 }
 void shadow(V a,double r){
   for(int i=0;i<18;i++)tri(a,a+ring(X,Z*.42,i*Math.PI/9)*r,a+ring(X,Z*.42,(i+1)*Math.PI/9)*r,0x28152c);
 }
 void warrior(V a,double s,int j,bool detail){
  V p=a+Y*(1.32*s),h=p+Y*(.41*s);
  shadow(a,.54*s);
  for(int k=-1;k<=1;k+=2){
   V toe=a+X*(k*.218*s)+Z*(k*.14*s);
   rod(toe,p-Y*(.49*s)+X*(k*.111*s),.085*s,.128*s,ink,6);
   line(toe,toe+Z*(.15*s),.087*s,ink);
  }
  rod(p-Y*(.79*s),p-Y*(.43*s),.31*s,.18*s,0x712331,8);
  rod(p-Y*(.56*s),p,.16*s,.34*s,iron,6);
  rod(p-Y*(.04*s),h,.155*s,.129*s,ink,8);
  rod(h-Y*(.22*s),h+Y*(.18*s),.16*s,.204*s,ink,7);
  rod(h+Y*(.04*s),h+Y*(.37*s),.235*s,0,iron,7);
  V hand=p+X*(.43*s)+Z*(.14*s)-Y*(.09*s);
  V dir=ring(Y,X,.17*Math.Sin(t*2+j)+(shot==2&&detail?ease(tm*.46)*1.28:0));
  line(hand-dir*(1.14*s),hand+dir*(1.12*s),.028*s,0x754139);
  rod(hand+dir*(1.12*s),hand+dir*(1.47*s),.079*s,0,lit,5);
  if(detail){
   line(p,hand,.085*s,iron);
   line(h-X*.123*s+Z*.187*s,h+X*.123*s+Z*.187*s,.017*s,red);
   V shield=p-X*(.3*s)+Z*(.35*s)-Y*(.2*s);
   rod(shield,shield+Z*.06*s,.39*s,.36*s,gold,12);
   rod(shield+Z*.06*s,shield+Z*.15*s,.345*s,.15*s,iron,12);
   orb(shield+Z*.15*s,.086*s,.09*s,.089*s,gold);
  }
 }
 void world(){
  double ang=.45*Math.Sin(tm*.68),height=1.4,dist=3.85,tilt=.05;
  if(shot==0){dist=17-tm*2;tilt=1.11;ang=t*.53;height=0;}
  if(shot==1){dist=4.55-1.88*u;height=1.54;ang=-.78+.85*u;tilt=-.13;}
  if(shot==2){dist=tm<4?4.6-.28*tm:6+Math.Sin(t);ang=tm<4?-.36+.19*tm:1.13-.16*tm;height=1.18;tilt=.0;}
  if(shot==3){ang=tm<4?-.93+tm*.27:1.19-.13*(tm-4);dist=tm<4?3.7:2.89;}
  if(shot==4||shot==5){if(u<.49){height=1.71;dist=1.89+.26*Math.Cos(t);ang=.42*Math.Sin(t);}else{height=1.25;dist=3.95;ang=-.69+u;}}
  if(shot==6){dist=4.82;height=1.56;tilt=-.13;ang=-.79+u*1.15;}
  if(shot==7){dist=4.49;ang=.95*Math.Sin(tm*.97);tilt=.21+.25*Math.Cos(tm*1.1);}
  if(shot==8){height=1.62;dist=3.7+.9*ease(u*3);ang=-.56+u;}
  if(shot==9){dist=3.75+.84*u;ang=.81-.9*u;height=1.16;tilt=-.05;}
  V aim=Y*height; if(shot==8&&u>.38&&u<.56)aim+=X*(.054*Math.Sin(t*81));
  rgt=ring(X,Z,-ang);cam=aim+(ring(Z,X,ang)*Math.Cos(tilt)+Y*Math.Sin(tilt))*dist;dir=(aim-cam).unit();up=rgt.cross(dir);
  double sx=W*(.24+.058*Math.Sin(ang*3)),sy=H*.29;
  if(shot==9)sx=W*.52;
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
    int i=y*W+x;dep[i]=100;double f=(double)y/H;
    int col=mix(0x28234e,0xff7841,f*1.94);
    double ds=Math.Sqrt((x-sx)*(x-sx)+(y-sy)*(y-sy));
    col=mix(col,0xffd187,Math.Max(0,1-ds/329));
    if(ds<82)col=0xffedaf;
    if(f>.47+.024*Math.Sin(x*.031+ang*5)+.009*Math.Sin(x*.106))col=0x88434f;
    if(f>.52+.012*Math.Cos(x*.052+ang*8))col=mix(0x984336,0x221525,(f-.52)*2);
    if(shot>0&&f>.52){
      double horizon=.47-tilt;
      if(f>horizon+.01){double d=1/(f-horizon);
       col=mix(col,0xed7842,.042*(1+Math.Sin(d*31+ang*8+.008*x+Math.Sin(x*.024+d*2)+((shot==1||shot==7)?t*9:0))));}
    }
    if(shot==0)col=mix(0xa44b35,0x4d2832,ds/460);
    pix[i]=col;
  }
  if(shot==0){
   for(int i=0;i<156;i++){double a=i*.21+t*.17;V p=ring(X,Z,a)*(.67+i*.046);warrior(p,.57,i,false);}
   return;
  }
  for(int j=0;j<32;j++){
   double a=j*.195;pointe(ring(X,Z,a)*8,j);
   if(j%4==0){
    V baseP=ring(X,Z,a)*7.58;line(baseP,baseP+Y*4.3,.032,ink);
    V last=baseP+Y*4.21;
    for(int b=1;b<13;b++){V h=baseP+Y*(4.21+.09*Math.Sin(b*.5-t*6))+X*(b*.15)+Z*(.18*Math.Sin(b*.65-6*t));quad(last,h,h-Y*(.82-.06*b),last-Y*(.88-.06*b),j%8==0?red:0xf78617);last=h;}
   }
  }
  if(shot==2){warrior(new V(0,0,0),1.16,0,true);for(int i=-2;i<=2;i++)if(i!=0)warrior(X*(i*.95)-Z*.58,1,i,true);}
  else hero();
  if(shot==1||shot==3){for(int i=-1;i<=1;i+=2)wheel(X*(i*.71)+Y*.26,Z,Y,.426,-t*8,0);V deck=Y*.046;
  quad(deck-X*.69-Z*.46,deck+X*.69-Z*.46,deck+X*.69+Z*.46,deck-X*.69+Z*.46,0x572534);
  for(int i=-1;i<=1;i+=2){
   V edge=deck+X*(i*.63);
   quad(edge-Z*.47,edge+Z*.43,edge+Z*.43+Y*.67,edge-Z*.47+Y*.33,0x9b3523);
   line(edge+Z*.43+Y*.67,edge-Z*.47+Y*.33,.039,gold);
   line(edge+Z*.43,edge+Z*.43+Y*.67,.039,gold);
  }
  quad(deck-X*.63+Z*.43,deck+X*.63+Z*.43,deck+X*.63+Z*.43+Y*.39,deck-X*.63+Z*.43+Y*.39,0x97261e);
  line(deck-X*.63+Z*.43+Y*.39,deck+X*.63+Z*.43+Y*.39,.03,gold);
  orb(deck+Y*.23+Z*.46,.135,.133,.046,gold);}
  if(shot==3||shot==4||shot==8)for(int i=0;i<8;i++){
   double f=(t*1.54+i*.138)%1;
   V p=shot==3?Y*(1.45+i*.021)+Z*(.84+f*3)+X*(.19+f*Math.Sin(i)*1.8):new V((i%2==0?1:-1)*(4-5*f),2.61-.23*i-.7*f,(shot==4?-.6:.85)+Math.Cos(i)*.12);
   V d=shot==3?Z:(i%2==0?X*(-1):X)-Y*.16;
   line(p,p-d*.66,.009,lit);rod(p,p+d*.088,.028,0,iron);
  }
 }
 void pointe(V p,int j){if((p-cam).dot(dir)>1.8)warrior(p,1+.061*Math.Sin(j*5),j,false);
 if(shot>=3&&shot<=8&&j%3==0&&p.z<1)warrior(p*(.32+.015*Math.Sin(j+t)),1,j,true);}
 byte[] draw(int frame){
  t=frame/24.0;shot=0;while(shot<9&&t>=cuts[shot+1])shot++;tm=t-cuts[shot];u=tm/(cuts[shot+1]-cuts[shot]);world();
  for(int i=0;i<N;i++){
   double z=dep[i];int c=pix[i],x=i%W,y=i/W;
   if(z<80){
    if(x>0&&x<W-1&&y>0&&y<H-1&&(dep[i+1]>z+.11||dep[i-1]>z+.11||dep[i+W]>z+.11||dep[i-W]>z+.11))c=0x170f23;
    c=mix(c,0xf38751,shot==0?.13:Math.Min(.69,Math.Max(0,z-4.65)*.112));
   }
   double a=(x-216)/309.0,b=(y-323)/500.0;
   c=mix(c,0x180f28,.38*(a*a+b*b));
   if((shot==8||shot==5)&&Math.Abs(u-.403)<.017)c=mix(c,0xffe8a8,.62*(1-Math.Abs(u-.403)/.017));
   buf[i*3]=(byte)(c>>16);buf[i*3+1]=(byte)(c>>8);buf[i*3+2]=(byte)c;
  }
  for(int j=0;j<126;j++){
   int x=(int)((j*173+t*22+27*Math.Sin(j*6+t)+W)%W),y=(int)(H-1-(j*137+t*(31+j%71))%H);
   for(int k=0;k<=(j%5==0?3:0);k++){int i=(y+k)*W+x;if(i>=N)continue;buf[i*3]=255;buf[i*3+1]=(byte)(210-28*k);buf[i*3+2]=98;}
  }
  return buf;
 }
 static void Main(string[] args){
  Stream o=Console.OpenStandardOutput();if(args.Length>0){foreach(string f in args){byte[] b=new Film().draw(int.Parse(f));o.Write(b,0,b.Length);}return;}
  Film[] team=new Film[6];for(int i=0;i<6;i++)team[i]=new Film();
  for(int j=0;j<1824;j+=6){Parallel.For(0,6,i=>team[i].draw(j+i));foreach(Film worker in team)o.Write(worker.buf,0,N*3);}
 }
}

