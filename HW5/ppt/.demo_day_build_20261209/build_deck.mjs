import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {PresentationFile,FileBlob} from '@oai/artifact-tool';

const DIR=path.dirname(fileURLToPath(import.meta.url));
const SKILL='C:/Users/Han/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations';
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(SKILL,'container_tools/native_layout_slots.mjs')));
const {makeSpeakerNotesParagraphs,applyPresentationChartFont}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')));
const A=JSON.parse(await fs.readFile(path.join(DIR,'assets.json'),'utf8'));
for (const asset of Object.values(A)) asset.blob = new Uint8Array(await fs.readFile(asset.path));
const presentation=await PresentationFile.importPptx(await FileBlob.load(path.join(DIR,'theme_seed.pptx')));
presentation.slides.keep([]);
const FONT='NanumGothic';
const C={text:'#242630',muted:'#4C5360',purple:'#6874B9',deep:'#4D5A9B',gray:'#8E98B1',pale:'#B7BFE4',gold:'#F3DC99',line:'#D8DDEA',bg:'#FAFBFE',white:'#FFFFFF',red:'#B95661',green:'#5F9A83'};
presentation.theme.colorScheme={name:'보라색 발표',themeColors:{dk1:C.text,lt1:C.white,dk2:C.muted,lt2:C.bg,accent1:C.purple,accent2:C.deep,accent3:C.gray,accent4:C.pale,accent5:C.gold,accent6:C.line,tx1:C.text,tx2:C.muted,bg1:C.white,bg2:C.bg,hlink:'#5369B5',folHlink:'#8272A8'}};

function shape(s,name,x,y,w,h,fill='none',stroke='none',sw=0,geometry='rect'){
  return s.shapes.add({name,geometry,position:{left:x,top:y,width:w,height:h},fill,line:{fill:stroke,width:sw,style:'solid'}});
}
function text(s,name,t,x,y,w,h,size=20,color=C.text,bold=false,align='left'){
  const a=shape(s,name,x,y,w,h);a.text=t;
  a.text.style={fontFamily:FONT,fontSize:`${size}pt`,color,bold,alignment:align,verticalAlignment:'top',insets:0};
  return a;
}
function poly(s,name,points,fill,stroke=C.deep,sw=2,close=true){
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);const x=Math.min(...xs),y=Math.min(...ys),w=Math.max(.1,Math.max(...xs)-x),h=Math.max(.1,Math.max(...ys)-y);
  const commands=[{moveTo:{x:points[0][0]-x,y:points[0][1]-y}},...points.slice(1).map(p=>({lineTo:{x:p[0]-x,y:p[1]-y}})),...(close?[{close:{}}]:[])];
  return s.shapes.add({name,geometry:'custom',position:{left:x,top:y,width:w,height:h},fill,line:{fill:stroke,width:sw,style:'solid'},customPaths:[{width:w,height:h,commands}]});
}
function line(s,name,a,b,color=C.deep,width=3,dashed=false){
  const x=Math.min(a[0],b[0]),y=Math.min(a[1],b[1]);
  return s.shapes.add({name,geometry:'custom',position:{left:x,top:y,width:Math.max(.1,Math.abs(b[0]-a[0])),height:Math.max(.1,Math.abs(b[1]-a[1]))},fill:'none',line:{fill:color,width,style:dashed?'dashed':'solid'},customPaths:[{width:Math.max(.1,Math.abs(b[0]-a[0])),height:Math.max(.1,Math.abs(b[1]-a[1])),commands:[{moveTo:{x:a[0]-x,y:a[1]-y}},{lineTo:{x:b[0]-x,y:b[1]-y}}]}]});
}
function arrow(s,name,a,b,color=C.deep,width=3,dashed=false){
  line(s,name,a,b,color,width,dashed);const theta=Math.atan2(b[1]-a[1],b[0]-a[0]),r=13;
  poly(s,name+' 화살촉',[b,[b[0]-r*Math.cos(theta-.4),b[1]-r*Math.sin(theta-.4)],[b[0]-r*Math.cos(theta+.4),b[1]-r*Math.sin(theta+.4)]],color,color,1);
}
function dot(s,name,x,y,r=5,color=C.deep){return shape(s,name,x-r,y-r,r*2,r*2,color,'none',0,'ellipse');}
function image(s,key,x,y,w,h){return s.images.add({blob:A[key].blob,contentType:'image/png',alt:key,fit:'contain',position:{left:x,top:y,width:w,height:h}});}
function note(s,cues,sources){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}
function foot(s,t){text(s,'Footnote',t,50,670,1150,32,10.5,C.muted,false);}
function caption(s,t,x,y,w=500){return text(s,'Image label',t,x,y,w,34,19,C.deep,true);}

const master=presentation.masters.add('Demo Day body master');
shape(master,'Theme right purple rail',1266,0,14,720,C.purple);
addSlideNumber(master,{position:{left:1180,top:690,width:42,height:20},style:{fontFamily:FONT,fontSize:'10.5pt',color:C.muted,alignment:'right',insets:0}});
const layout=presentation.layouts.add('Demo Day content');layout.setParentLayoutId(master.id);
shape(layout,'Theme layout purple rail',1266,0,14,720,C.purple);
const title=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:48,top:27,width:1165,height:67},style:{fontFamily:FONT,fontSize:'32pt',color:C.purple,bold:false,insets:0}});
const sublayout=presentation.layouts.add('Demo Day content with subtitle');sublayout.setParentLayoutId(master.id);
shape(sublayout,'Theme layout purple rail',1266,0,14,720,C.purple);
const subtitleTitle=defineLayoutSlot(sublayout,{name:'Title',type:'title',index:0,position:{left:48,top:27,width:1165,height:67},style:{fontFamily:FONT,fontSize:'32pt',color:C.purple,bold:false,insets:0}});
const subtitle=defineLayoutSlot(sublayout,{name:'Subtitle',type:'subtitle',index:1,position:{left:50,top:105,width:1150,height:40},style:{fontFamily:FONT,fontSize:'17.5pt',color:C.muted,insets:0}});
const covermaster=presentation.masters.add('Demo Day cover master');
shape(covermaster,'Theme right purple rail',1266,0,14,720,C.purple);
const coverlayout=presentation.layouts.add('Demo Day cover');coverlayout.setParentLayoutId(covermaster.id);
shape(coverlayout,'Theme layout purple rail',1266,0,14,720,C.purple);
const coverTitle=defineLayoutSlot(coverlayout,{name:'Title',type:'title',index:0,position:{left:58,top:166,width:584,height:260},style:{fontFamily:FONT,fontSize:'42pt',color:C.purple,bold:false,insets:0}});
function body(t,st=''){
  const s=presentation.slides.add({layoutId:st?sublayout.id:layout.id});
  fillLayoutSlot(s,st?subtitleTitle:title,t);if(st)fillLayoutSlot(s,subtitle,st);
  s.background.fill=C.white;return s;
}
const SOURCE4='HW4 Report_2024-10189-한재준.pdf';
const SOURCE5='HW5 Report_2024-10189-한재준_수정4.pdf';

// 1. Cover. Documentary subject photo from the user.
{
 const s=presentation.slides.add({layoutId:coverlayout.id});s.background.fill=C.white;
 image(s,'cover_real',704,0,562,720);
 fillLayoutSlot(s,coverTitle,'Cornell Box\n실시간 렌더링과\n광선 추적');
 text(s,'Subtitle','HW4 & HW5 Demo Day',60,465,590,46,23,C.deep);
 line(s,'Theme cover title rule',[60,437],[638,437],C.purple,1.6);
 text(s,'Author','한재준\n2024-10189',60,602,540,66,18.5,C.muted);
 note(s,[
  '방문자에게 먼저 실제 사진과 결과 비교를 보여준다. 짧은 설명은 2, 3, 7, 9, 11쪽 순서로 진행하고 관심에 따라 다른 장을 선택한다.',
  '같은 Cornell Box 장면을 HW4에서는 실시간 래스터화로, HW5에서는 광선 추적으로 구현한 작업이라고 소개한다.',
  '13쪽은 BVH 분할 원리에 대한 질문이 나올 때 사용하는 부록이다.'
 ],['직접 촬영: HW5/code/pictures/Cornell Box.jpg. 표지 구성에 맞춘 가로 크롭이며 밝기와 색은 변경하지 않았다.','테마: ppt/Purple Theme.thmx. 테마의 NanumGothic, 보라색 계열과 오른쪽 세로 띠를 사용했다.','폰트: Google Fonts, Nanum Gothic. https://github.com/google/fonts/tree/main/ofl/nanumgothic']);
}

// 2. Comparison is the walk-up entry point.
{
 const s=body('실제 사진과 HW4, HW5 결과 비교');
 const xs=[50,449,848],keys=['real_overview','hw4_overview','hw5_overview'];
 ['실제 사진','HW4','HW5'].forEach((v,i)=>{caption(s,v,xs[i],139,365);image(s,keys[i],xs[i],188,365,355);});
 text(s,'Panel heading','실시간 래스터화',449,568,365,37,22,C.deep);
 text(s,'Panel heading','오프라인 광선 추적',848,568,365,37,22,C.deep);
 text(s,'Viewing cue','컵의 수면, 천장의 반사, 그림자 경계를 비교해 보세요',50,617,1150,37,20,C.text);
 foot(s,'세 영상의 같은 정규화 영역을 확대했습니다. 밝기와 색은 따로 보정하지 않았습니다.');
 note(s,['새로운 방문자가 오면 이 장을 먼저 보여준다. 어떤 이미지가 더 실제 사진처럼 보이는지 자연스럽게 물어본다.','HW4는 빠르게 장면을 탐색하는 방식이고 HW5는 오래 계산하며 여러 번 반사되는 빛과 투명체 경로를 추적하는 방식이다.','원본 사진과 3D 장면의 카메라와 재질이 측정치로 정확히 보정된 것은 아니므로 동일 픽셀의 절대 오차 비교로 제시하지 않는다.'],['직접 촬영 4128×3096: HW5/code/pictures/Cornell Box.jpg.','HW4 960×720: HW5/code/pictures/HW4_render.png.','HW5 2560×1920, 32768 spp: HW5/code/outputs/rendered_cornell_box.png.','공통 크롭: u=.25~.79, v=.23~.93. HW4의 화면 상단 HUD는 공통 크롭 범위 밖이다.']);
}

// 3. Two native, editable mechanism sketches.
{
 const s=body('HW4는 래스터화, HW5는 광선 추적');
 caption(s,'HW4',55,140);caption(s,'HW5',685,140);
 text(s,'Panel heading','삼각형을 화면에 투영',55,184,530,42,23,C.text);
 text(s,'Panel heading','픽셀에서 장면으로 광선 추적',685,184,530,42,23,C.text);
 poly(s,'HW4 triangle',[[80,390],[245,265],[282,473]],C.pale,C.deep,2);
 for(let i=0;i<4;i++)for(let j=0;j<4;j++)shape(s,`HW4 pixel ${i}-${j}`,405+j*32,300+i*32,32,32,(i+j)%3===0?C.purple:C.bg,C.line,1);
 arrow(s,'Raster projection',[288,375],[382,375],C.deep,4);
 text(s,'Diagram label','3D 모델',76,493,230,34,18,C.muted);
 text(s,'Diagram label','화면의 픽셀',404,450,180,34,18,C.muted);
 shape(s,'HW5 screen',704,293,118,151,C.bg,C.line,2);
 for(let i=1;i<4;i++)line(s,'Screen grid',[704+i*29.5,293],[704+i*29.5,444],C.line,1);
 for(let i=1;i<5;i++)line(s,'Screen grid',[704,293+i*30],[822,293+i*30],C.line,1);
 dot(s,'Selected pixel',763,368,8,C.deep);
 poly(s,'Scene triangle',[[1085,283],[1007,466],[1197,466]],C.pale,C.deep,2);
 arrow(s,'Camera ray',[777,368],[1040,388],C.deep,4);
 arrow(s,'Reflected path',[1040,388],[956,272],C.purple,3);
 text(s,'Diagram label','픽셀',714,463,150,34,18,C.muted);
 text(s,'Diagram label','표면과 빛의 경로',1008,493,230,34,18,C.muted);
 text(s,'HW4 explanation','그림자와 반사, 굴절을\n각각의 렌더 패스로 근사',55,570,540,77,21,C.text);
 text(s,'HW5 explanation','반사와 굴절, 간접광을\n하나의 경로 추적 과정에서 계산',685,570,540,77,21,C.text);
 note(s,['HW4에서 투영된 삼각형이 어느 픽셀을 덮는지 정하고 셰이더에서 조명을 계산한다. 그림자 맵, 평면 반사, 화면 공간 굴절 등 추가 패스를 조합한다.','HW5는 카메라 광선의 교차점을 찾고 다음 반사 또는 굴절 방향으로 진행한다. 이 반복 과정이 여러 표면 사이의 빛 전달을 만든다.','두 방식 모두 실제 사진을 그대로 복사한 것이 아니라 HW2에서 만든 장면과 조명 및 재질을 계산한 결과다.'],[SOURCE4+', 3-1, 3-6~3-11.',SOURCE5+', 3-6.','HW4/code/main.py, HW5/code/tracer.py']);
}

// 4. Shadow-map diagram.
{
 const s=body('HW4: 광원에서 본 깊이로 그림자를 판정');
 caption(s,'1. 광원 시점에서 깊이 저장',55,145,650);
 caption(s,'2. 표면 깊이와 비교',808,145,410);
 shape(s,'Ground',60,553,675,25,C.line);
 shape(s,'Occluder',310,350,145,203,C.gray);
 shape(s,'Light',115,231,73,34,C.gold,C.deep,1.5);
 text(s,'Diagram label','광원',105,190,170,34,19);
 poly(s,'Shadow area',[[455,553],[691,553],[455,472]],'#ECEEF5','none',0);
 arrow(s,'Unoccluded ray',[172,265],[261,549],C.purple,3);
 arrow(s,'Occluded ray near',[178,265],[359,350],C.deep,3);
 line(s,'Occluded ray blocked',[359,350],[663,553],C.muted,2,true);
 dot(s,'Near hit',359,350,7,C.deep);dot(s,'Surface hit',663,553,7,C.deep);
 text(s,'Diagram label','먼저 만난 표면',350,295,300,36,18,C.deep);
 text(s,'Diagram label','그 뒤의 바닥은 그림자',419,588,340,44,19,C.text);
 text(s,'Diagram label','깊이 맵의 값',810,235,390,35,20,C.muted);
 text(s,'Depth sample','가까운 표면',810,279,390,51,28,C.deep,true);
 arrow(s,'Depth comparison',[989,339],[989,393],C.purple,4);
 text(s,'Diagram label','현재 바닥의 깊이가 더 멀면',810,417,390,38,20,C.text);
 text(s,'Shadow verdict','빛이 가려짐',810,465,390,54,29,C.deep,true);
 text(s,'PCF note','주변 3×3 비교 결과를 평균해\n그림자 경계를 부드럽게 표현',810,566,390,78,19,C.text);
 foot(s,'깊이 비교의 개념도입니다. 실제 구현은 여러 광원 샘플과 PCF를 함께 사용합니다.');
 note(s,['빛 입장에서 가장 먼저 보이는 깊이를 먼저 저장한다. 이후 장면의 표면을 같은 광원 좌표로 옮겨 깊이를 비교한다.','면광원의 여러 샘플과 주변 3×3 PCF 비교를 이용한다. 물이나 컵을 통과하는 그림자에는 별도 투과율 패스를 곱한다.','그림의 점선은 가려져서 도달하지 않는 경로를 설명하기 위한 표시다.'],[SOURCE4+', 3-6, 3-7, 3-13.','HW4/code/shadow_map.py, lighting.py, transmission_shadow.py']);
}

// 5. HW4 appearance and a camera reflection sketch.
{
 const s=body('HW4: 간접광과 반사를 따로 계산');
 image(s,'hw4_surface',50,156,690,450);
 caption(s,'Hemicube 기반 간접광',800,150,405);
 text(s,'GI explanation','표면을 작은 패치로 나누고\n보이는 비중만큼 빛을 전달',800,197,405,80,20,C.text);
 shape(s,'Patch',839,344,76,24,C.pale,C.deep,1.5);
 poly(s,'Hemicube sketch',[[839,344],[825,320],[825,294],[902,294],[916,320],[915,344]],'none',C.purple,2);
 for(const p of [[805,285],[855,270],[950,282]])arrow(s,'Hemicube sample',[875,310],p,C.gray,2);
 text(s,'GI count','난반사 4차수 누적',800,384,405,36,19,C.deep);
 caption(s,'대칭 카메라의 평면 반사',800,453,405);
 line(s,'Reflection plane',[817,532],[1203,532],C.deep,3);
 dot(s,'Real camera',861,492,8,C.purple);dot(s,'Mirror camera',861,572,8,C.gray);
 line(s,'Camera symmetry',[861,492],[861,572],C.gray,1.5,true);
 arrow(s,'Mirror capture',[876,568],[1100,536],C.purple,2.5);
 text(s,'Diagram label','반사면',1115,548,100,28,16.5,C.muted);
 text(s,'Specular explanation','대칭 위치에서 장면을 다시 렌더링',800,613,420,35,18.5,C.text);
 foot(s,'왼쪽은 HW4 렌더링의 천장과 상자 부분입니다.');
 note(s,['빨간 상자와 벽에서 반사된 빛이 천장과 다른 표면을 밝히는 간접광은 Hemicube로 가시성과 form factor를 구하고 난반사를 4차수까지 누적해 근사한다.','물체 모습이 코팅된 상자 앞면이나 PVC에 비치는 정반사는 대칭 카메라에서 캡처한 평면 반사 영상으로 합성한다. 두 효과는 별도 계산이다.','물과 컵에서는 이미 그린 배경을 복사하여 화면 공간의 굴절 근사를 적용하고 Fresnel 및 흡수를 합성한다. HW5의 다중 경계 광선 추적과 구분한다.'],[SOURCE4+', 3-8~3-12.','HW4/report_assets/box_closeup.png.','HW4/code/ceiling_bounce.py, hemicube.py, planar_reflection.py']);
}

// 6. Extra-credit example, useful for walk-up visitors.
{
 const s=body('HW4 확장: 촛불 연회장');
 image(s,'great_hall',50,144,790,495);
 text(s,'Panel heading','절차적으로 만든 장면',892,170,320,42,23,C.deep,true);
 text(s,'Geometry','아치 창, 식탁, 식기와\n공중 촛불을 코드로 배치',892,223,320,92,20,C.text);
 text(s,'Panel heading','52개 광원',892,349,320,42,23,C.deep,true);
 text(s,'Lights','천장과 촛불, 창가 조명\n주요 8개 광원에 그림자 맵',892,401,320,90,20,C.text);
 text(s,'Extra effects','환경맵 반사\n바닥의 평면 반사\n광원의 bloom',892,526,320,107,20,C.text);
 note(s,['Cornell Box 안을 촛불 연회장으로 확장한 HW4 Extra Credit 결과다. 외부 3D 모델 대신 기본 도형과 단면 회전으로 geometry를 생성했다.','같은 식기 메시를 instancing으로 반복 배치하고, 촛불과 책에 시간에 따른 움직임을 줬다.','광원은 총 52개이고 그림자 맵은 주요 8개에만 적용한다. 투명체는 alpha 합성이며 이 장면에서는 굴절을 구현하지 않았다.','실시간 데모가 가능하면 카메라 이동과 빛의 반짝임을 직접 보여주는 장으로 사용할 수 있다.'],[SOURCE4+', 5. Details (Extra Credit).','HW4/report_assets/code_extra_latest.png.','HW4/code_extra/great_hall.py, geometry.py, renderer.py, shaders.py']);
}

// 7. Path tracing: editable room cross-section and ray paths.
{
 const s=body('HW5: 픽셀에서 출발한 광선의 경로 추적');
 shape(s,'Room back',317,187,574,365,C.bg,C.line,1);
 shape(s,'Red wall',317,187,25,163,'#E9C3C6');shape(s,'Floor',317,552,574,19,C.line);
 shape(s,'Area emitter',548,187,144,22,C.gold,C.deep,1.5);
 text(s,'Diagram label','면광원',558,145,190,35,19,C.text);
 shape(s,'Camera',80,344,105,74,C.pale,C.deep,2);
 poly(s,'Camera front',[[185,364],[218,345],[218,420],[185,400]],C.pale,C.deep,2);
 text(s,'Diagram label','카메라',75,438,180,35,19,C.text);
 const p1=[642,550],p2=[344,350],p3=[587,209];
 arrow(s,'Primary ray',[218,390],p1,C.deep,4);
 arrow(s,'Diffuse continuation',p1,p2,C.purple,4);
 arrow(s,'Light hit',p2,p3,C.purple,4);
 arrow(s,'Direct shadow connection',p1,[654,209],C.gray,2,true);
 for(const p of [p1,p2])dot(s,'Surface event',...p,7,C.deep);
 text(s,'Diagram label','1차 광선',250,465,180,36,18,C.deep);
 text(s,'Diagram label','다음 방향',440,335,170,36,18,C.deep);
 text(s,'Diagram label','광원까지 가시성 검사',670,315,245,38,17,C.muted);
 text(s,'Panel heading','표면마다 반복',965,182,250,42,23,C.deep,true);
 text(s,'Path step 1','가장 가까운 교차점',965,245,250,70,20);
 text(s,'Path step 2','직접광 기여 계산',965,341,250,70,20);
 text(s,'Path step 3','반사 또는 굴절 후\n다음 교차점 탐색',965,437,250,95,20);
 text(s,'Estimator','여러 경로의 기여를 평균하여 픽셀 색을 계산',318,615,880,40,22,C.text);
 foot(s,'2D 단면 개념도입니다. 점선은 광원을 직접 샘플링하는 연결입니다.');
 note(s,['카메라에서 시작해 표면에 닿을 때마다 빛의 기여와 경로 가중치 throughput을 갱신한다. 재귀적인 광학 과정을 반복문으로 구현했다.','회색 점선은 면광원 샘플까지의 직접 연결이고 보라색 실선은 BSDF로 고른 다음 방향이다. 일반 표면에서는 두 추정 방법을 MIS로 결합한다.','벽에서 색을 받아 다시 바닥으로 전달하는 경로들이 color bleeding을 만든다. 광원에 닿는 방법 자체를 모두 간접광이라고 부르지 않도록 구분한다.'],[SOURCE5+', 3-6.','HW5/code/tracer.py: trace_path, direct_brdf, shadow_transmittance.','Pharr et al., PBRT 4e, A Better Path Tracer. https://pbr-book.org/4ed/Light_Transport_I_Surface_Reflection/A_Better_Path_Tracer']);
}

// 8. Four controlled effects images with native labels.
{
 const s=body('HW5: 부드러운 그림자와 색 번짐');
 caption(s,'비교 기준',280,125,405);caption(s,'적용 결과',748,125,405);
 image(s,'indirect_off',280,170,408,229.5);image(s,'indirect_on',748,170,408,229.5);
 image(s,'hard_shadow',280,435,408,229.5);image(s,'soft_shadow',748,435,408,229.5);
 text(s,'Panel heading','간접광',50,240,195,42,23,C.deep,true);
 text(s,'Indirect label','벽에서 반사된\n빛의 색이 전달',50,294,195,83,18.5,C.text);
 text(s,'Panel heading','면광원',50,490,195,42,23,C.deep,true);
 text(s,'Shadow label','중심 한 점과\n여러 위치 샘플링',50,543,195,83,18.5,C.text);
 foot(s,'320×240, 512 spp 비교 결과입니다. 각 비교에서 카메라와 노출, seed를 유지했습니다.');
 note(s,['첫 행은 확산 간접 경로를 끈 결과와 켠 결과다. 붉은 벽의 색이 천장과 안쪽으로 전달되는 차이를 설명한다.','둘째 행은 같은 면광원의 중심만 이용한 비교와 여러 위치를 샘플링한 비교다. 물체에서 떨어진 표면에서 반그림자의 경계가 부드러워진다.','이 이미지는 개발 중 재질 설정으로 저장한 동일 조건 비교이며 최신 최종 이미지와 재질 및 노출이 완전히 같지는 않다. denoising은 적용하지 않았다.'],[SOURCE5+', p.11.','HW5 Report_2024-10189-한재준.docx에 보관된 그림 3에서 이미지 영역을 추출했다.','두 비교 모두 320×240, 512 spp. 기존 480×360 표시 이미지를 같은 범위 y=.2~.95로 크롭했다.']);
}

// 9. Cup material: photographs and a native optical cross-section.
{
 const s=body('HW5: 컵 벽과 물을 통과하는 빛');
 caption(s,'실제 사진',50,144,335);caption(s,'HW5',412,144,335);
 image(s,'real_cup',50,196,335,335);image(s,'hw5_cup',412,196,335,335);
 text(s,'Cup mechanism','컵 벽의 두께와 닫힌 물 메시\n굴절, 흡수와 플라스틱 내부 산란',50,563,695,81,20,C.text);
 const x=826,y=235;
 poly(s,'Cup outer wall',[[x,y],[x+29,y+302],[x+259,y+302],[x+288,y]],'none',C.deep,5,false);
 poly(s,'Cup inner wall',[[x+13,y+9],[x+42,y+286],[x+246,y+286],[x+275,y+9]],'none',C.purple,2,false);
 poly(s,'Water volume',[[x+29,y+111],[x+42,y+286],[x+246,y+286],[x+259,y+111]],'#E4E8F6','none',0);
 line(s,'Water level',[x+35,y+128],[x+253,y+128],C.purple,2.5);
 poly(s,'Meniscus left',[[x+29,y+111],[x+32,y+121],[x+38,y+127],[x+57,y+128]],'none',C.purple,3,false);
 poly(s,'Meniscus right',[[x+231,y+128],[x+248,y+127],[x+256,y+121],[x+259,y+111]],'none',C.purple,3,false);
 arrow(s,'Entering ray',[x-42,y+164],[x+22,y+190],C.deep,3);
 arrow(s,'Refracted ray',[x+22,y+190],[x+167,y+218],C.deep,3);
 arrow(s,'Reflection at meniscus',[x+253,y+128],[x+204,y+63],C.gray,2.5);
 text(s,'Diagram label','메니스커스',880,163,305,38,20,C.deep);
 text(s,'Diagram label','플라스틱 1.49',821,566,350,35,18,C.text);
 text(s,'Diagram label','물 1.333',821,610,350,35,18,C.text);
 foot(s,'오른쪽은 단면 개념도이며 굴절률은 장면에 설정한 값입니다.');
 note(s,['플라스틱 겉벽과 속벽, 바닥과 테두리를 이어 두께 있는 컵 메시를 만든다. 물도 윗면, 옆면, 바닥이 이어진 닫힌 메시다.','Fresnel 확률로 반사나 굴절을 고르고 매질 스택으로 공기, 플라스틱, 물의 순서를 관리한다. 흡수는 내부에서 이동한 거리의 함수다.','플라스틱에는 GGX 표면 거칠기와 내부 등방성 산란을 적용했다. 최종 roughness=.006, scattering=12.0이며 불투명도를 단순히 높인 후처리와 다르다.','메니스커스는 벽 가까운 좁은 구간을 원호로 올린 모델링이다. 높이 약 1.2 mm, 폭 약 2.8 mm로 수면 가장자리의 법선과 밝은 반사를 조정했다.','HW4는 배경 영상의 UV를 옮겨 읽는 화면 공간 굴절 근사였다. HW5는 실제 컵 벽과 물 경계를 따라 경로를 추적한다.'],['직접 촬영 및 HW5 최종 렌더링의 같은 영역: u=.32~.53, v=.64~.92.','HW5/code/cup_geometry.py, water_surface.py, rough_dielectric.py, volume.py, tracer.py.','HW5/code/outputs/rendered_cornell_box.json, scene.config.materials와 geometry.','PBRT 4e, Rough Dielectric BSDF. https://pbr-book.org/4ed/Reflection_Models/Rough_Dielectric_BSDF']);
}

// 10. Sampling quality comparison, no denoising.
{
 const s=body('샘플을 늘려 노이즈를 줄였습니다','최종 2560×1920, 32768 spp, 약 5시간 8분 (RTX 4060)');
 [16,128,1024].forEach((n,i)=>{
  const x=50+i*399;
  caption(s,`${n} spp`,x,159,355);image(s,`spp_${n}`,x,205,355,266.25);
  image(s,`spp_${n}_cup`,x+92,493,171,171);
 });
 foot(s,'비교 이미지는 320×240이며 denoising을 사용하지 않았습니다. 최종 시간은 고해상도 렌더 계산 시간입니다.');
 note(s,['각 픽셀 내부에서 여러 카메라 광선을 쏘고 조명과 반사 방향도 샘플링하여 평균을 구한다. 노이즈가 줄어드는 대신 계산 시간이 증가한다.','이 세 이미지는 같은 개발 중 재질 설정의 320×240 결과다. 16, 128, 1024 spp의 렌더 계산 시간은 각각 .307, 2.403, 19.231초였다.','최종 2560×1920, 32768 spp 결과는 별도 실행 기록이다. render_seconds=18481.4078379초로 5시간 8분 1초이며, JIT와 로딩 및 최종 저장을 포함한 전체 프로세스 시간은 아니다.','진행 콜백 등을 포함한 renderer elapsed는 18776.3305487초로 5시간 12분 56초다. 최종 결과와 비교 이미지 모두 denoising은 사용하지 않았다.'],[SOURCE5+', p.12.','HW5 Report_2024-10189-한재준.docx, 그림 7과 8의 비교 자료.','HW5/code/outputs/rendered_cornell_box.json.']);
}

// 11. Native data-linked charts; two methods solve different bottlenecks.
{
 const s=body('교차 검사와 렌더링을 가속했습니다');
 caption(s,'BVH: 삼각형 묶음 건너뛰기',50,139,550);
 caption(s,'CUDA: 픽셀별 병렬 처리',687,139,535);
 shape(s,'BVH L',93,217,160,128,'#EFF1F9',C.purple,1.5);
 shape(s,'BVH R',366,217,160,128,'#F5F6FB',C.gray,1.5);
 for(const [x,y] of [[123,259],[192,290],[395,267],[473,304]])poly(s,'BVH triangle',[[x,y-16],[x-17,y+13],[x+17,y+13]],C.pale,C.deep,1);
 arrow(s,'BVH ray',[55,282],[187,282],C.deep,3);dot(s,'BVH hit',187,282,5,C.deep);
 line(s,'BVH skipped',[200,282],[565,282],C.gray,2,true);
 text(s,'BVH skip label','더 먼 상자의 검사 생략',225,363,370,35,18,C.muted);
 for(let i=0;i<4;i++)for(let j=0;j<10;j++)shape(s,`GPU pixel ${i}-${j}`,712+j*42,211+i*35,30,25,(i+j)%3?C.pale:C.purple);
 text(s,'GPU label','여러 픽셀을 동시에 계산',715,363,450,35,18,C.muted);
 function chart(x,cats,values,max){
  const c=s.charts.add('bar',{
    position:{left:x,top:411,width:551,height:212},categories:cats,
    series:[{name:'렌더 계산 시간 (초)',values,valuesFormatCode:'0.000',fill:C.purple,points:[{idx:0,fill:C.gray},{idx:1,fill:C.purple}]}],
    hasLegend:false,barOptions:{direction:'bar',grouping:'clustered',gapWidth:90},
    xAxis:{visible:true,textStyle:{typeface:FONT,fontSize:'15pt',fill:C.text},majorGridlines:null,line:{fill:'none',width:0}},
    yAxis:{visible:false,min:0,max,majorGridlines:null,line:{fill:'none',width:0}},
    dataLabels:{showValue:true,numberFormatCode:'0.000" s"',numberFormatSourceLinked:false,position:'outEnd',textStyle:{typeface:FONT,fontSize:'15pt',fill:C.text}},
    chartFill:'none',chartLine:{fill:'none',width:0},plotAreaFill:'none',plotAreaLine:{fill:'none',width:0},
  });applyPresentationChartFont(c,{fontFamily:FONT});return c;
 }
 chart(50,['순차 검사','BVH'],[1.663451,.035113],2.1);
 chart(687,['CPU','GPU'],[5.520898,1.431599],7.0);
 text(s,'BVH speedup','약 47.37배',51,625,550,40,21,C.deep,true);
 text(s,'GPU speedup','약 3.86배',688,625,530,40,21,C.deep,true);
 foot(s,'왼쪽: CPU 12 threads, 128×96, 4 spp. 오른쪽: 320×240, 64 spp, CPU FP64와 GPU FP32 경로 비교.\n개발 중 장면에서 3회 측정한 중앙값이며 JIT, 로딩, 이미지 저장은 제외했습니다.');
 note(s,['BVH는 광선 하나가 검사하는 삼각형 수를 줄이고, CUDA는 서로 독립적인 픽셀 작업을 병렬로 계산한다. 서로 다른 종류의 가속이다.','왼쪽은 CPU 12 workers, 128×96, 4 spp, max_depth=12, diffuse_bounces=3, light_samples=1, seed=2026의 3회 중앙값이다. BVH 구축 약 .905초는 막대의 렌더 시간에서 제외했다.','오른쪽은 320×240, 64 spp, max_depth=24, diffuse_bounces=6, light_samples=4의 3회 중앙값이다. CPU 경로는 FP64이고 GPU는 FP32 경로와 FP64 누적이므로 정밀도가 다르다. GPU는 RTX 4060, tile=131072, block=64다.','이 소형 벤치마크는 12월 6일 개발 중 장면 기준이며 최종 재질과 노출을 조정한 고해상도 렌더의 실행 기록과 구분한다.','BVH 분할 방법을 묻는 방문자에게는 13쪽 부록으로 이동해 12-bin SAH를 설명한다.'],[SOURCE5+', p.10, BVH 및 CPU/GPU 비교 표.','속도 배율: 1.663451/.035113=47.3742, 5.520898/1.431599=3.85646.','HW5/code/bvh.py, cuda_backend.py, cuda_kernels.py.']);
}

// 12. Compare small material details, without claiming a physical calibration.
{
 const s=body('사진과 비교하며 재질과 형상을 조정했습니다');
 caption(s,'실제 사진',250,144,400);caption(s,'HW5',775,144,400);
 text(s,'Panel heading','천장',50,235,165,40,23,C.deep,true);
 text(s,'Detail label','붉은빛과 반사',50,281,165,72,18,C.text);
 image(s,'real_ceiling',250,199,400,141);image(s,'hw5_ceiling',775,199,400,141);
 text(s,'Panel heading','상자 앞면',50,434,175,42,23,C.deep,true);
 text(s,'Detail label','표면의 굴곡과\n코팅된 질감',50,484,180,76,18,C.text);
 image(s,'real_box',326,379,248,225);image(s,'hw5_box',851,379,248,225);
 text(s,'Remaining differences','컵의 미세한 표면과 인쇄물의 광택에는 차이가 남습니다',50,624,1150,39,20,C.text);
 foot(s,'각 비교는 같은 정규화 영역을 확대한 것입니다. 실제 재질과 카메라 응답을 측정해 보정한 결과는 아닙니다.');
 note(s,['천장의 광택 반사와 붉은 간접광, 상자 앞면의 휘어짐과 코팅의 반사를 사진을 보며 조정했다. 바깥 나무 바닥의 나뭇결은 개선 범위에 넣지 않았다.','상자 한자 부근에는 완만한 불룩함을 더해 법선과 명암이 달라지도록 했다. 사진의 국소적인 하이라이트와 같은 모양을 완전히 재현하지는 못했다.','여기서 재질값과 광원값은 사진을 보고 정한 값이다. 정확한 카메라 응답이나 재질 측정을 통한 물리적인 검증이라고 제시하지 않는다.','마무리할 때 처음의 전체 비교로 돌아가거나, 방문자가 관심을 보이는 컵 재질과 BVH 원리로 이동한다.'],['직접 촬영과 최신 HW5 최종 결과. 천장 크롭 u=.285~.735, v=.295~.455. 상자 크롭 u=.45~.64, v=.43~.66.','HW5/code/scene.json: ceiling, box_front, geometry.box_logo_bulge.','HW5/code/scene.py: _box_faces.']);
}

// 13. A native editable SAH diagram, kept separate from the main walk-up path.
{
 const s=body('부록: 12-bin SAH로 분할 위치 선택');
 text(s,'SAH step 1','1. 삼각형 중심 좌표를 한 축 기준으로 12개 bin에 배치',50,145,1150,42,22,C.text);
 const x0=72,y=279,bw=92,counts=[1,1,0,2,0,0,0,0,2,0,0,2];
 counts.forEach((n,i)=>{
  shape(s,`SAH bin ${i+1}`,x0+i*bw,y,bw,100,i<4?'#EDF0FA':'#F7F2E5',C.line,1);
  for(let j=0;j<n;j++)dot(s,'Triangle AABB center',x0+i*bw+bw/2,n===1?y+50:y+30+j*38,7,i<4?C.purple:C.gray);
  text(s,'Bin number',String(i+1),x0+i*bw,y+115,bw,29,16.5,C.muted,false,'center');
 });
 line(s,'Chosen SAH boundary',[x0+4*bw,y-22],[x0+4*bw,y+102],C.deep,4);
 text(s,'Selected boundary','선택된 경계 예시',x0+4*bw-140,219,330,36,19,C.deep,true);
 text(s,'Left group','왼쪽 4개',x0,y+166,bw*4,36,19,C.purple,false,'center');
 text(s,'Right group','오른쪽 4개',x0+bw*4,y+166,bw*8,36,19,C.muted,false,'center');
 text(s,'SAH step 2','2. 각 경계의 비용을 계산',50,517,640,40,22,C.text);
 text(s,'SAH formula','C = Aleft × Nleft + Aright × Nright',608,517,610,42,21,C.deep);
 text(s,'SAH definition','A: 자식 AABB의 표면적, N: 포함된 삼각형 수',50,566,1130,36,17.5,C.muted);
 text(s,'SAH step 3','3. x, y, z축 후보 중 비용이 가장 작은 경계로 두 묶음을 생성',50,624,1160,42,21,C.text);
 note(s,['한 노드의 삼각형들을 두 자식으로 나눌 위치를 고르는 문제다. 12개 bin은 임시 분류이고 자식 노드가 12개 생기는 것은 아니다.','경계마다 왼쪽과 오른쪽 삼각형들의 AABB를 구한다. 큰 상자는 광선에 걸릴 가능성이 커지고 많은 삼각형은 일단 들어온 뒤 검사 비용이 크므로 표면적과 개수의 곱으로 비용을 근사한다.','x, y, z의 후보 중 최소 비용을 고르고 leaf에 4개 이하가 남을 때까지 반복한다. 실제 코드에서는 삼각형 AABB의 중심을 분류 좌표로 쓴다.','그림의 경계는 개념 예시다. 실제 장면은 12196개 삼각형, 7667개 BVH 노드, 최대 깊이 19다. 깊이 60의 안전 제한도 있다.','부모 표면적과 공통 상수는 같은 부모 안의 후보 비교에서 생략한다. leaf 비용과 비교해 분할을 조기 종료하는 완전한 SAH 최적화는 구현하지 않았다.'],['HW5/code/bvh.py: build_bvh.','PBRT 4e, Bounding Volume Hierarchies. https://pbr-book.org/4ed/Primitives_and_Intersection_Acceleration/Bounding_Volume_Hierarchies','사용한 동일 개념도: ppt 준비 전에 제작한 report/figures_수정3/04_12bin_sah_simple.png. 본 슬라이드는 각 도형과 문자를 native 개체로 다시 그렸다.']);
}

const out=path.join(DIR,'candidate_raw.pptx');
await(await PresentationFile.exportPptx(presentation)).save(out);
await fs.writeFile(path.join(DIR,'deck_model.json'),(await presentation.inspect({kind:'slide,textbox,chart,notes',maxChars:200000})).ndjson);
console.log(JSON.stringify({output:out,slides:presentation.slides.items.length,fonts:FONT,nativeCharts:2}));
