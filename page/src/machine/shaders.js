// All GLSL of the machine. Millimetres, Z up. Pass 1 writes which piece and which way the surface looks; everything seen is worked out once per dot after that.
export const FETCH = `
uniform sampler2D tPlace,tRow,tMove;uniform vec4 uOpen;uniform vec2 uOpenX;
vec3 turn(vec4 q,vec3 v){vec3 t=2.*cross(q.xyz,v);return v+q.w*t+cross(q.xyz,t);}
vec4 rowAt(int r,int k){int i=r*4+k;return texelFetch(tRow,ivec2(i&2047,i>>11),0);}
struct Inst{vec3 p;vec4 q;int row;int mv;};
Inst inst(int i){i*=2;ivec2 u=ivec2(i&2047,i>>11);vec4 a=texelFetch(tPlace,u,0),b=texelFetch(tPlace,u+ivec2(1,0),0);int w=int(a.w);Inst r;r.p=a.xyz;r.q=b;r.row=w&16383;r.mv=w>>14;return r;}
float openBy(float stage,float x){float a=clamp(uOpen.x*uOpen.y-stage,0.,1.);a=a*a*(3.-2.*a);return x<uOpenX.x||x>uOpenX.y?0.:a;}
vec3 moved(vec4 m,vec3 p){return vec3(p.x,m.x*p.y-m.y*p.z+m.z,m.y*p.y+m.x*p.z+m.w);}
vec3 unmoved(vec4 m,vec3 p){vec2 q=p.yz-m.zw;return vec3(p.x,m.x*q.x+m.y*q.y,-m.y*q.x+m.x*q.y);}
vec3 slid(Inst t,int mvrow){vec4 d=rowAt(t.row,1);if(uOpen.x<=0.||d.w<0.)return vec3(0);return d.xyz*openBy(d.w,t.p.x);}
`;
export const gbufVert = `${FETCH}
layout(location=0) in uvec4 aPos;uniform usampler2D tList,tDraw;uniform sampler2D tGeo;uniform int uDraw;uniform mat4 uVP;uniform vec3 uEye;uniform vec4 uCut;uniform float uWhole;
flat out uint vId;out vec3 vN;out float vCut;
#ifdef MULTI
#define DRAW gl_DrawID
#else
#define DRAW uDraw
#endif
void main(){int d=DRAW;uvec2 dr=texelFetch(tDraw,ivec2(d&2047,d>>11),0).xy;int k=int(dr.y)+gl_InstanceID;uint id=texelFetch(tList,ivec2(k&2047,k>>11),0).x;vec4 g=texelFetch(tGeo,ivec2(int(dr.x)&2047,int(dr.x)>>11),0);
Inst t=inst(int(id));vec4 rs=rowAt(t.row,0);vec3 p=(g.xyz+vec3(aPos.xyz)*g.w)*rs.xyz;vec4 m=texelFetch(tMove,ivec2(t.mv,0),0);p=turn(t.q,p)+t.p;p=moved(m,p)+slid(t,0);
vec2 o=vec2(float(aPos.w&255u),float(aPos.w>>8u))/127.-128./127.;vec3 n=vec3(o,1.-abs(o.x)-abs(o.y));if(n.z<0.)n.xy=(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.);n=turn(t.q,normalize(n/rs.xyz));vN=vec3(n.x,m.x*n.y-m.y*n.z,m.y*n.y+m.x*n.z);
vId=id;vCut=(t.mv>0&&uWhole>.5)?1.:uCut.w-dot(uCut.xyz,p);gl_Position=uVP*vec4(p-uEye,1.);}`;
export const gbufFrag = `flat in uint vId;in vec3 vN;in float vCut;
layout(location=0) out uint oId;layout(location=1) out ivec2 oN;
vec2 oct(vec3 n){n/=abs(n.x)+abs(n.y)+abs(n.z);return n.z>=0.?n.xy:(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.);}
void main(){
#ifdef CUT
if(vCut<0.)discard;
#endif
vec3 n=normalize(vN);bool b=!gl_FrontFacing;if(b)n=-n;oId=(vId+1u)|(b?0x80000000u:0u);oN=ivec2(round(oct(n)*32767.));}`;
export const fullVert = `out vec2 vUv;void main(){vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1)*4.-1.;vUv=p*.5+.5;gl_Position=vec4(p,0,1);}`;
export const SCREEN = `
uniform usampler2D tId;uniform isampler2D tN;uniform sampler2D tDepth;uniform vec4 uProj;uniform mat3 uCam;uniform vec3 uEye;uniform vec2 uSize;
// uProj: tan of half the picture sideways and up, near, far. uCam: right, up, back
float lin(float d){float n=uProj.z,f=uProj.w;return 2.*n*f/(f+n-(d*2.-1.)*(f-n));}
vec3 ray(vec2 uv){return uCam*vec3((uv*2.-1.)*uProj.xy,-1.);}
vec3 unoct(vec2 o){vec3 n=vec3(o,1.-abs(o.x)-abs(o.y));if(n.z<0.)n.xy=(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.);return normalize(n);}
`;
export const ENV = `
// the engine room as far as light goes: white walls, rows of lamps under the deck, dark below
vec3 envAt(vec3 r,float a){float up=r.z*.5+.5;vec3 c=mix(vec3(.05,.055,.06),vec3(.34,.37,.4),smoothstep(.15-a*.4,.75+a*.3,up));
float s=mix(.03,.6,a),k=1./(1.+a*9.);if(r.z>.02){vec2 q=r.xy/r.z;float x=abs(fract(q.y*.7+.5)-.5)/.7,y=abs(fract(q.x*.5)-.5)/.5;float l=(1.-smoothstep(.10-s*.1,.10+s,x))*(1.-smoothstep(.7-s*.3,.7+s,y))*smoothstep(.02,.35,r.z);c+=vec3(1.,.95,.86)*l*9.*k;}return c;}
`;
export const shadeFrag = `${FETCH}${SCREEN}${ENV}
in vec2 vUv;out vec4 oC;uniform vec4 uMatA[80],uMatB[80];uniform float uGhost,uLamp,uDark;uniform uint uPicked;uniform vec3 uKey;uniform vec4 uCut;uniform float uTime;uniform sampler2D tMark;
void main(){ivec2 px=ivec2(gl_FragCoord.xy);uint w=texelFetch(tId,px,0).x;vec3 rd=ray(vUv);float d=texelFetch(tDepth,px,0).x;vec3 V=normalize(-rd);
if(w==0u){oC=vec4(envAt(-V,.25)*.35,1.);return;}
bool back=(w>>31)>0u;int id=int(w&0x7fffffffu)-1;float z=lin(d);vec3 P=uEye+rd*z,N=unoct(vec2(texelFetch(tN,px,0).xy)/32767.);Inst t=inst(id);vec4 r0=rowAt(t.row,0);int m=int(r0.w);vec4 A=uMatA[m],B=uMatB[m];vec3 base=A.rgb;float rough=A.w,metal=B.y;
if(back&&uCut.w<1e8){base=vec3(.42,.025,.02);N=uCut.xyz;rough=.45;metal=0.;}
float nv=max(dot(N,V),.02);vec3 F0=mix(vec3(.04),base,metal),R=reflect(-V,N);vec3 irr=envAt(N,1.)*1.1;float a=rough*rough;vec3 L=normalize(uKey),H=normalize(L+V);float nl=max(dot(N,L),0.),nh=max(dot(N,H),0.),D=a*a/(3.1416*pow(nh*nh*(a*a-1.)+1.,2.));
vec3 F=F0+(max(vec3(1.-rough),F0)-F0)*pow(1.-nv,5.);vec3 c=base*(1.-metal)*(irr+nl*1.5)+envAt(R,rough)*F+D*.25/max(nv,.1)*nl*F0*4.;
vec4 mk=texelFetch(tMark,ivec2(id&2047,id>>11),0);c+=vec3(1.,.18,.02)*mk.x*mk.x*3.;
if(uPicked>0u){if(mk.y>.5)c=c*1.15+.02;else{float g=dot(c,vec3(.3,.6,.1));c=mix(c,vec3(g)*.22+.01,uGhost);}}
oC=vec4(c,1.);}`;
export const resolveFrag = `in vec2 vUv;out vec4 oC;uniform sampler2D tNow,tOld;uniform float uMix;void main(){vec4 a=texture(tNow,vUv);oC=uMix>=1.?a:mix(texture(tOld,vUv),a,uMix);}`;
export const toneFrag = `in vec2 vUv;out vec4 oC;uniform sampler2D tHdr;uniform float uExp;
vec3 agx(vec3 v){const mat3 M=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);v=M*max(v,1e-10);v=clamp((log2(v)+12.47393)/16.5,0.,1.);vec3 x=v,x2=x*x,x4=x2*x2;v=15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232;
v=pow(max(v,0.),vec3(1.2));float l=dot(v,vec3(.2126,.7152,.0722));v=l+(v-l)*1.12;
const mat3 I=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);return clamp(I*v,0.,1.);}
void main(){vec3 c=texture(tHdr,vUv).rgb*uExp;oC=vec4(agx(c),1.);}`;
