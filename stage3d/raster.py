import moderngl as gl
import numpy as np
import struct, sys

ctx = gl.create_standalone_context(
    **({"backend": "egl"} if sys.platform == "linux" else {})
)
w = int(sys.argv[1])
h = w * 16 // 9
with open("data.bin", "rb") as f:
    nv, ni, num = struct.unpack("III", f.read(12))
    V = ctx.buffer(f.read(nv * 40))
    I = ctx.buffer(f.read(ni * 4))
    frames = np.fromfile(f, np.float32).reshape(-1, 24 + 16 * num)
maps = ctx.texture((4, num), 4, dtype="f4")
maps.use(0)
vert = """#version 330
uniform sampler2D xf;
uniform mat4 vp;
in vec3 pos,nor,col; in float ix;
out vec3 c,n,p;
void main(){
 int i=int(ix);
 mat4 m=mat4(texelFetch(xf,ivec2(0,i),0),texelFetch(xf,ivec2(1,i),0),texelFetch(xf,ivec2(2,i),0),texelFetch(xf,ivec2(3,i),0));
 if(m[3].w<.1){gl_Position=vec4(2,2,2,1);return;}
 vec4 v=m*vec4(pos,1);p=v.xyz;n=normalize(transpose(inverse(mat3(m)))*nor);c=col;gl_Position=vp*v;
}"""
frag = """#version 330
in vec3 c,n,p;
uniform vec3 eye;
uniform float t,flash;
out vec4 f;
void main(){
 vec3 N=normalize(n),E=normalize(eye-p),L=normalize(vec3(-.67,.85,.61)),B=normalize(vec3(.6,.65,-.65));
 float gold=step(.63,c.r)*step(.21,c.g)*(1.-step(.09,c.b)),lit=step(.9,c.r)*step(.71,c.g)*(1.-step(.39,c.b));
 float a=max(0.,dot(N,L)),r=pow(1.-clamp(dot(N,E),.0,1.),3.);
 float spec=pow(max(0.,dot(normalize(E+L),N)),36.);
 vec3 l=c*(vec3(.245,.185,.31)+vec3(1.52,1.23,.92)*a+vec3(.1,.15,.32)*max(N.y,0.));
 l+=vec3(1.,.56,.21)*(.21+gold*1.2)*spec+vec3(1.,.47,.16)*max(dot(N,B),0.)*(.13+r*1.74);
 l+=vec3(.19,.46,.77)*r*max(-N.x,0.)*.5+lit*vec3(2.,1.17,.27);
 float d=length(eye-p);
 if(p.y<.01)l*=.34+.48*smoothstep(.13,.94,length(p.xz));
 float fog=smoothstep(1.4,8.,-p.z);
 l=mix(l,vec3(.49,.14,.13)+.22*max(0.,1.-abs(p.x)),fog*.87);
 vec2 uv=gl_FragCoord.xy/vec2(WIDTH,HEIGHT)-.5;
 if(length(p)>16.) {
 vec3 dir=normalize(p-eye);
 float sunset=smoothstep(0.,.52,dir.y+.09);
 l=mix(vec3(1.42,.35,.084),vec3(.046,.024,.125),sunset);
 l+=vec3(1.,.52,.14)*.035/(.05+length(dir.xy-vec2(-.15,.12)));
 l+=vec3(.085,.035,.012)*pow(abs(sin(82.*dir.y+1.4*sin(dir.x*13.)+sin(dir.x*6.))),6.);
 }
 l+=vec3(1.,.53,.14)*(flash+max(0.,.26-length(uv-vec2(-.24,.37)))*.57);
 l=clamp((l*(2.51*l+.03))/(l*(2.43*l+.59)+.14),0.,1.);
 f=vec4(pow(l,vec3(.4545))*(1.-.64*dot(uv,uv)),1.);
}"""
frag = frag.replace("WIDTH", str(float(w))).replace("HEIGHT", str(float(h)))
prog = ctx.program(vertex_shader=vert, fragment_shader=frag)
vao = ctx.vertex_array(prog, [(V, "3f 3f 3f 1f", "pos", "nor", "col", "ix")], I)
fb = ctx.simple_framebuffer((w, h), components=4, samples=0)
out = ctx.simple_framebuffer((w, h), components=4)
fb.use()
ctx.enable(gl.DEPTH_TEST)


def draw(i):
    fr = frames[i]
    maps.write(fr[24:].tobytes())
    prog["vp"].write(fr[:16].tobytes())
    prog["eye"].value = tuple(fr[16:19])
    prog["flash"].value = fr[19]
    fb.clear(1, 0.57, 0.31, 1)
    vao.render()
    ctx.copy_framebuffer(out, fb)
    return out.read(components=4)


for i in range(len(frames)):
    sys.stdout.buffer.write(draw(i))
