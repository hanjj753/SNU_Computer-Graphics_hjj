import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {PresentationFile,FileBlob} from '@oai/artifact-tool';
const DIR=path.dirname(fileURLToPath(import.meta.url));
const OLD=path.join(path.dirname(DIR),'.demo_day_build_20261209');
const SKILL='C:/Users/Han/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations';
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(SKILL,'container_tools/native_layout_slots.mjs')));
const {makeSpeakerNotesParagraphs,applyPresentationChartFont}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')));
const A=JSON.parse(await fs.readFile(path.join(DIR,'assets.json'),'utf8'));
for(const a of Object.values(A))a.blob=new Uint8Array(await fs.readFile(a.path));
const presentation=await PresentationFile.importPptx(await FileBlob.load(path.join(OLD,'theme_seed.pptx')));
presentation.slides.keep([]);
const FONT='NanumGothic';
const C={text:'#242630',muted:'#4C5360',purple:'#6874B9',deep:'#4D5A9B',gray:'#8E98B1',pale:'#B7BFE4',gold:'#F3DC99',line:'#D8DDEA',bg:'#FAFBFE',white:'#FFFFFF',red:'#B95661',green:'#5F9A83'};
presentation.theme.colorScheme={name:'보라색 발표',themeColors:{dk1:C.text,lt1:C.white,dk2:C.muted,lt2:C.bg,accent1:C.purple,accent2:C.deep,accent3:C.gray,accent4:C.pale,accent5:C.gold,accent6:C.line,tx1:C.text,tx2:C.muted,bg1:C.white,bg2:C.bg,hlink:'#5369B5',folHlink:'#8272A8'}};
function shape(s,name,x,y,w,h,fill='none',stroke='none',sw=0,geometry='rect'){
 return s.shapes.add({name,geometry,position:{left:x,top:y,width:w,height:h},fill,line:{fill:stroke,width:sw,style:'solid'}});
}
function text(s,name,t,x,y,w,h,size=20,color=C.text,bold=false,align='left'){
 const a=shape(s,name,x,y,w,h);a.text=t;a.text.style={fontFamily:FONT,fontSize:`${size}pt`,color,bold,alignment:align,verticalAlignment:'top',insets:0};return a;
}
function poly(s,name,pts,fill,stroke=C.deep,sw=2,close=true){
 const x=Math.min(...pts.map(p=>p[0])),y=Math.min(...pts.map(p=>p[1]));
 const w=Math.max(.1,Math.max(...pts.map(p=>p[0]))-x),h=Math.max(.1,Math.max(...pts.map(p=>p[1]))-y);
 return s.shapes.add({name,geometry:'custom',position:{left:x,top:y,width:w,height:h},fill,line:{fill:stroke,width:sw,style:'solid'},customPaths:[{width:w,height:h,commands:[{moveTo:{x:pts[0][0]-x,y:pts[0][1]-y}},...pts.slice(1).map(p=>({lineTo:{x:p[0]-x,y:p[1]-y}})),...(close?[{close:{}}]:[])]}]});
}
function line(s,name,a,b,col=C.deep,width=2,dashed=false){
 const x=Math.min(a[0],b[0]),y=Math.min(a[1],b[1]),w=Math.max(.1,Math.abs(b[0]-a[0])),h=Math.max(.1,Math.abs(b[1]-a[1]));
 return s.shapes.add({name,geometry:'custom',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:col,width,style:dashed?'dashed':'solid'},customPaths:[{width:w,height:h,commands:[{moveTo:{x:a[0]-x,y:a[1]-y}},{lineTo:{x:b[0]-x,y:b[1]-y}}]}]});
}
function arrow(s,name,a,b,col=C.deep,width=3,dashed=false){line(s,name,a,b,col,width,dashed);const t=Math.atan2(b[1]-a[1],b[0]-a[0]),r=12;poly(s,name+' head',[b,[b[0]-r*Math.cos(t-.4),b[1]-r*Math.sin(t-.4)],[b[0]-r*Math.cos(t+.4),b[1]-r*Math.sin(t+.4)]],col,col,1);}
function dot(s,n,x,y,r=5,col=C.deep){return shape(s,n,x-r,y-r,r*2,r*2,col,'none',0,'ellipse');}
function image(s,key,x,y,w,h){if(!A[key])throw Error('Missing asset '+key);return s.images.add({blob:A[key].blob,contentType:'image/png',alt:key,fit:'contain',position:{left:x,top:y,width:w,height:h}});}
function note(s,cues,sources){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}
function foot(s,t){text(s,'Footnote',t,50,673,1140,27,10.5,C.muted);}
function caption(s,t,x,y,w=530){text(s,'Panel heading',t,x,y,w,36,20,C.deep,true);}
function eq(s,t,x,y,w=530,h=57,size=21){shape(s,'Equation background',x,y,w,h,C.bg);text(s,'Equation',t,x+14,y+12,w-28,h-16,size,C.deep);}
function step(s,n,heading,detail,x,y,w=530){dot(s,'Step '+n,x+17,y+18,16,C.purple);text(s,'Step index',String(n),x+2,y+4,30,34,17,C.white,true,'center');text(s,'Step heading',heading,x+47,y,w-47,36,21,C.deep,true);if(detail)text(s,'Step explanation',detail,x+47,y+43,w-48,77,18.5,C.text);}
function box(s,t,x,y,w,h=65,fill=C.bg,col=C.deep,size=19){shape(s,'Diagram node',x,y,w,h,fill,C.line,1);text(s,'Diagram node label',t,x+10,y+14,w-20,h-18,size,col,false,'center');}
const master=presentation.masters.add('Demo Day content master');
shape(master,'Theme right purple rail',1266,0,14,720,C.purple);
addSlideNumber(master,{position:{left:1180,top:690,width:42,height:20},style:{fontFamily:FONT,fontSize:'10.5pt',color:C.muted,alignment:'right',insets:0}});
const layout=presentation.layouts.add('Demo Day content');layout.setParentLayoutId(master.id);
shape(layout,'Theme layout purple rail',1266,0,14,720,C.purple);
const title=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:48,top:27,width:1165,height:67},style:{fontFamily:FONT,fontSize:'32pt',color:C.purple,insets:0}});
const subtitle=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:50,top:106,width:1150,height:38},style:{fontFamily:FONT,fontSize:'17pt',color:C.muted,insets:0}});
function body(t,st=''){const s=presentation.slides.add({layoutId:layout.id});s.background.fill=C.white;fillLayoutSlot(s,title,t);fillLayoutSlot(s,subtitle,st);return s;}
const S4='HW4 Report_2024-10189-한재준.pdf';
const S5='HW5 Report_2024-10189-한재준_수정4.pdf';
const comparisonIndex=[];
function compare({hw,title:ttl,sub,off,on,offLabel='OFF',onLabel='ON',left,right,detail='',sources=[]}){
 const s=body(`${hw} | ${ttl}`,sub);
 caption(s,offLabel,50,153,550);caption(s,onLabel,665,153,550);
 image(s,off,50,195,550,350);image(s,on,665,195,550,350);
 line(s,'Comparison separator',[50,565],[1215,565],C.line,1.3);
 text(s,'OFF observation',left,50,587,550,68,19.5,C.text);
 text(s,'ON observation',right,665,587,550,68,19.5,C.text);
 foot(s,hw==='HW4'?'같은 카메라와 노출 2.4에서 해당 기능만 변경한 960×720 캡처. 표시 영역 확대.':detail||'같은 장면, 320×240, 512 spp, seed 2026. 해당 기능만 변경. Denoising 미적용.');
 note(s,[sub,left.replaceAll('\n',' '),right.replaceAll('\n',' '),...(detail?[detail]:[]),'새 방문자에게는 1쪽으로 돌아가 전체 결과부터 비교한 뒤 관심 있는 기능을 선택했다.'],sources);
 comparisonIndex.push({slide:presentation.slides.items.length,title:ttl,off,on});return s;
}

// 1: first page is a result comparison, without a cover.
{
 const s=body('실제 사진과 HW4, HW5 결과 비교','같은 Cornell Box를 실시간 래스터화와 오프라인 광선 추적으로 재현했다');
 const xs=[50,449,848];
 ['실제 사진','HW4','HW5'].forEach((v,i)=>caption(s,v,xs[i],166,365));
 ['real_overview','hw4_overview','hw5_overview'].forEach((v,i)=>image(s,v,xs[i],213,365,354));
 text(s,'Photo description','촬영한 기준 장면',50,592,365,36,20,C.text);
 text(s,'HW4 description','래스터화 + 보조 렌더 패스',449,592,365,36,19,C.text);
 text(s,'HW5 description','경로 추적 + 32768 spp',848,592,365,36,19,C.text);
 foot(s,'한재준 2024-10189  |  같은 정규화 영역 확대, 밝기·색 별도 보정 없음  |  컵·천장 반사·그림자 경계 비교');
 note(s,['별도의 표지 없이 이 비교 화면에서 설명을 시작한다. 실물과 두 결과를 먼저 보고 관심 있는 차이에 따라 뒤의 기능 비교를 선택한다.','HW4 기능 비교 2~6쪽, HW5 기능 비교 7~14쪽, 알고리즘과 가속 설명 15~27쪽 순서다. 정해진 순서로 전부 발표할 필요는 없다.','세 장면은 같은 대상이지만 카메라와 재질이 실측으로 정확히 보정된 것은 아니다. 영상의 동일 픽셀 오차나 두 구현의 객관적인 우열을 주장하지 않는다.','HW5 최종 파일의 render_seconds는 18481.4078379초, elapsed_seconds는 18776.3305487초다.'],['직접 촬영 4128×3096: HW5/code/pictures/Cornell Box.jpg.','HW4 960×720: HW5/code/pictures/HW4_render.png.','HW5 2560×1920, 32768 spp: HW5/code/outputs/rendered_cornell_box.png 및 같은 이름의 JSON.','공통 크롭 u=.25~.79, v=.23~.93. 원본의 밝기와 색을 유지했다.','제공된 ppt/Purple Theme.thmx의 색과 NanumGothic을 사용했다.']);
}

// 2–6: controlled HW4 ablations, captured from the main Cornell Box implementation.
compare({hw:'HW4',title:'그림자 맵',sub:'광원에서 저장한 깊이를 비교해 상자와 도넛의 차폐를 계산했다',off:'hw4_shadows_off',on:'hw4_baseline',offLabel:'불투명체 차폐 OFF',onLabel:'그림자 맵 + PCF ON',left:'상자 아래와 도넛 주변의\n차폐 정보가 사라졌다',right:'16개 광원 위치의 그림자를 평균해\n부드러운 경계를 만들었다',detail:'비교에서는 shadow_visibility만 1로 고정했다. 컵·물의 투과 감쇠는 유지했다.',sources:['HW4/code/lighting.py: shadow_visibility.','HW4/code/shadow_map.py: AreaShadowMaps.','프레젠테이션용 숨김 창에서 같은 카메라로 캡처. 원본 소스는 수정하지 않았다.']});
compare({hw:'HW4',title:'다중 간접광',sub:'다른 표면에서 반사되어 들어오는 빛과 벽의 색 번짐을 더했다',off:'hw4_indirect_off',on:'hw4_baseline',offLabel:'간접광 OFF',onLabel:'패치 간 빛 전달 ON',left:'직접광이 닿지 않는 천장과\n상자 옆면이 어두워졌다',right:'붉은 벽의 색이 천장에 번지고\n그늘진 면의 밝기가 보완됐다',detail:'ceiling_indirect 반환값을 0으로 고정한 비교다. 직접광·평면 반사·노출은 유지했다.',sources:['HW4/code/ceiling_bounce.py: prepare, solve, bind_to.','HW4/code/shader.py: ceiling_indirect.','HW4/code/hemicube.py.']});
compare({hw:'HW4',title:'평면 반사',sub:'대칭 카메라로 장면을 다시 그려 PVC와 상자 코팅의 반사 영상에 사용했다',off:'hw4_planar_off',on:'hw4_baseline',offLabel:'주변 장면의 평면 반사 OFF',onLabel:'평면 반사 ON',left:'주변 장면의 반사가 빠져\n천장의 물체 비침이 약해졌다',right:'천장과 코팅된 면에\n주변 장면의 흐린 반사가 더해졌다',detail:'기존 PlanarReflections.enabled를 전환했다. 광원 직접 정반사와 간접광은 양쪽에 남아 있다.',sources:['HW4/code/planar_reflection.py: mirror_matrix, capture, bind_material.','HW4/code/shader.py: planar_texture 합성.']});
compare({hw:'HW4',title:'화면 공간 굴절',sub:'물과 컵을 통과해 보이는 배경의 위치를 굴절 방향에 따라 이동했다',off:'hw4_refraction_off_cup',on:'hw4_baseline_cup',offLabel:'배경 UV 이동 OFF',onLabel:'배경 UV 이동 ON',left:'배경이 원래 화면 위치에서\n거의 그대로 보였다',right:'컵 가장자리와 수면 아래에서\n배경이 휘어 보이도록 했다',detail:'컵·물의 배경 UV 변위만 제거했다. 투명도, 흡수, Fresnel 반사와 흐림은 유지했다. 화면 공간 근사이므로 변화는 국소적이다.',sources:['HW4/code/water_optics.py: WATER_FRAGMENT, refraction_strength.','HW4/code/cup_optics.py: cup_refraction_strength.','비교 크롭 u=.32~.53, v=.64~.92.']});
compare({hw:'HW4',title:'컵과 물의 투과 그림자',sub:'투명체를 완전히 불투명하게 막지 않고 통과한 빛의 세기를 감쇠했다',off:'hw4_transmission_off_cup',on:'hw4_baseline_cup',offLabel:'투명체 그림자 감쇠 OFF',onLabel:'Fresnel + 흡수 감쇠 ON',left:'컵과 물을 통과한 빛이\n감쇠 없이 바닥에 도달했다',right:'컵 바닥과 입구 주변의\n옅은 접촉 그림자가 생겼다',detail:'water_transmission과 cup_transmission만 1로 고정했다. 불투명체 그림자·카메라 굴절은 유지했다.',sources:['HW4/code/transmission_shadow.py: WaterTransmissionShadow, CupTransmissionShadow.','HW4/code/lighting.py: water_transmission, cup_transmission.','비교 크롭 u=.32~.53, v=.64~.92.']});

// 7–14: HW5, each slide isolates one switch or material coefficient.
compare({hw:'HW5',title:'사진 기반 텍스처',sub:'상자의 인쇄 이미지를 UV 좌표로 읽어 표면 색에 곱했다',off:'hw5_textures_off_box',on:'hw5_baseline_box',offLabel:'텍스처 OFF',onLabel:'텍스처 ON',left:'기본 재질의 색만 남아\n인쇄 무늬가 사라졌다',right:'제품 로고와 글씨, 과자 사진을\n상자 표면에 표현했다',sources:['HW5/code/scene.py: 텍스처 적재와 상자 UV.','HW5/code/sampling.py: texture_color.','HW5/code/tracer.py: flags[5].']});
compare({hw:'HW5',title:'간접광',sub:'확산 반사 경로를 계속 추적해 여러 표면 사이의 빛 전달을 계산했다',off:'hw5_indirect_off',on:'hw5_baseline',offLabel:'확산 경로 연장 OFF',onLabel:'확산 간접광 ON',left:'천장과 도넛의 그늘이\n강하게 어두워졌다',right:'색 번짐과 반사광으로\n어두운 영역이 자연스럽게 채워졌다',detail:'320×240, 512 spp, 같은 seed. --no-indirect는 확산·체적 경로의 연장을 끈다. 직접광·광택·유전체 경로는 유지된다.',sources:['HW5/code/tracer.py: can_diffuse, can_continue.','HW5/code/cuda_kernels.py: 대응 경로 추적 구현.']});
compare({hw:'HW5',title:'면광원과 부드러운 그림자',sub:'광원의 넓이에 걸쳐 위치를 표본화해 가려지는 비율을 평균했다',off:'hw5_hard_shadow',on:'hw5_baseline',offLabel:'광원 중심점으로 고정',onLabel:'면광원 위치 표본화',left:'도넛과 상자 그림자 경계가\n단단하게 나타났다',right:'광원의 일부만 가려지는 곳에\n반그림자가 생겼다',detail:'320×240, 512 spp, 같은 seed. --hard-shadows는 NEE의 광원 위치를 중심으로 고정하는 대조 조건이다. Denoising 미적용.',sources:['HW5/code/tracer.py: flags[7], direct_samples와 광원 위치 표본화.','HW5/code/cuda_kernels.py: hard-shadow ablation.']});
compare({hw:'HW5',title:'광택 반사',sub:'확산 성분 외에 주변 물체와 광원의 반사 성분을 추적했다',off:'hw5_reflection_off',on:'hw5_baseline',offLabel:'광택·일반 Fresnel 반사 OFF',onLabel:'반사 ON',left:'천장과 상자 코팅이\n상대적으로 무광처럼 보였다',right:'천장 비침과 상자 앞면의\n주변 장면 반사가 더해졌다',detail:'320×240, 512 spp, 같은 seed. --no-reflections는 광택 성분과 일반 유전체 반사를 끈다. 전반사는 유지된다.',sources:['HW5/code/tracer.py: ks, Fresnel branch.','HW5/code/scene.json: ceiling, box_front.']});
compare({hw:'HW5',title:'컵과 물의 굴절',sub:'공기·플라스틱·물을 지나는 경로의 방향을 Snell 법칙으로 갱신했다',off:'hw5hi_refraction_off_cup',on:'hw5hi_baseline_cup',offLabel:'유전체 전달 OFF',onLabel:'반사·굴절 경로 ON',left:'대조군은 회색 불투명 재질로 처리해\n배경과 물 내부가 보이지 않았다',right:'컵 벽과 물을 통과한 배경,\n수면 경계의 반사와 굴절이 나타났다',detail:'640×480, 1024 spp, 같은 seed. --no-refraction은 회색 불투명 대조군이다. 굴절 각도만 제거한 비교는 아니다. Denoising 미적용.',sources:['HW5/code/tracer.py: kind == 1, opaque-material ablation.','HW5/code/sampling.py: dielectric.','HW5/code/water_surface.py, cup_geometry.py.']});
compare({hw:'HW5',title:'매질의 RGB 흡수',sub:'매질 속에서 이동한 거리에 따라 채널별 에너지를 줄였다',off:'hw5hi_absorption_off_cup',on:'hw5hi_baseline_cup',offLabel:'흡수 계수 적용 OFF',onLabel:'Beer–Lambert 흡수 ON',left:'두꺼운 경로에서도 빛이 덜 줄어\n컵 가장자리의 색과 명암이 약해졌다',right:'광학 경로가 긴 가장자리에서\n채널별 감쇠가 더 강하게 나타났다',detail:'640×480, 1024 spp, 같은 seed. --no-absorption은 RGB 흡수만 끈다. 굴절·표면 거칠기·체적 산란은 유지된다. Denoising 미적용.',sources:['HW5/code/tracer.py: exp(-sigma_a * distance).','HW5/code/scene.json: plastic.absorption, water.absorption.']});
compare({hw:'HW5',title:'반투명 컵의 체적 산란',sub:'얇은 플라스틱 내부에서 빛의 방향이 무작위로 바뀌는 사건을 표본화했다',off:'hw5hi_scattering_off_cup',on:'hw5hi_baseline_cup',offLabel:'내부 산란 σs = 0',onLabel:'내부 산란 σs = 12',left:'배경이 비교적 선명하게 투과해\n컵이 더 맑게 보였다',right:'플라스틱 내부에서 빛이 퍼져\n반투명한 인상이 강해졌다',detail:'640×480, 1024 spp, 같은 seed. plastic.scattering만 변경했다. GGX 거칠기와 경계의 확산 성분은 유지했다. Denoising 미적용.',sources:['HW5/code/volume.py: free_flight, isotropic_direction.','HW5/code/tracer.py: media 내부의 산란 사건 처리.','HW5/code/scene.json: plastic.scattering = 12.0.']});
compare({hw:'HW5',title:'픽셀 내부 supersampling',sub:'같은 픽셀 안에서도 카메라 광선의 시작 위치를 분산해 경계를 평균했다',off:'hw5_aa_off_box',on:'hw5_baseline_box',offLabel:'픽셀 중심으로 고정',onLabel:'픽셀 내부 위치 분산',left:'많은 경로를 계산해도\n기하 경계의 계단 현상이 남았다',right:'비스듬한 윤곽과 글자 경계의\n픽셀 점유율을 평균했다',detail:'320×240, 양쪽 모두 512 spp. --no-aa는 카메라 위치만 픽셀 중심으로 고정한다. 광원·반사 경로의 표본화는 유지된다. 확대 표시, denoising 미적용.',sources:['HW5/code/tracer.py: render_pixel의 antialias 분기.','HW5/code/cuda_kernels.py: 카메라 표본 좌표.']});

// 15: overall pipeline, after the feature gallery.
{
 const s=body('두 렌더러의 계산 구조','HW4는 여러 보조 패스를 합성했고, HW5는 한 경로의 표면·매질 상호작용을 반복했다');
 caption(s,'HW4 | 화면을 그리는 과정',50,163);caption(s,'HW5 | 픽셀의 빛을 추정하는 과정',690,163);
 const left=['삼각형을 화면에 투영','그림자·간접광·반사 텍스처 참조','불투명 장면 → 컵 뒤 → 물 → 컵 앞','HDR 합성 → Reinhard → sRGB'];
 const right=['픽셀 내부의 카메라 광선 생성','BVH로 가장 가까운 교차점 검색','직접광 누적 + 다음 경로 표본화','여러 경로 평균 → Reinhard → sRGB'];
 [left,right].forEach((arr,j)=>arr.forEach((v,i)=>{const x=j?690:50,y=220+i*96;box(s,v,x,y,525,65,i===0?C.pale:C.bg);if(i<3)arrow(s,'Pipeline flow',[x+263,y+65],[x+263,y+88],C.gray,2);}));
 foot(s,'카메라와 재질은 같은 사진을 보고 조절했다. 화면 공간 근사와 경로 추적의 계산 범위는 다르다.');
 note(s,['앞의 비교 결과를 만든 알고리즘을 여기부터 설명한다. 각 열을 위에서 아래로 읽는다.','HW4는 고정된 장면의 그림자·환경·간접광을 재사용한다. 카메라가 움직이면 평면 반사처럼 시점에 의존하는 자료를 갱신한다.','HW5는 표면에서 광원으로 직접 연결하는 계산과 경로의 연장을 함께 사용한다. 카메라 경로가 광원에 닿는 경우는 직접광일 수도 있으므로 모두 간접광이라고 부르지 않는다.'],['HW4/code/main.py: on_draw.','HW5/code/tracer.py: trace_path, render_pixel.','HW5/code/image_io.py 및 HW4/code/linear_target.py.']);
}

// 16: rasterized shadows with explicit PCF operation.
{
 const s=body('HW4 | 그림자 맵과 3×3 PCF','광원 시점의 깊이와 현재 표면의 깊이를 비교한 뒤, 주변 9번의 판정을 평균했다');
 step(s,1,'광원 시점에서 깊이 저장','4×4로 분산한 16개 광원 위치마다\n2048×2048 깊이 맵을 생성했다',50,166,570);
 step(s,2,'표면을 광원 좌표로 변환','light VP × world position으로\nUV와 표면 깊이 z를 구했다',50,309,570);
 step(s,3,'가시성 판정과 평균','z − bias ≤ 저장 깊이면 빛 도달\nPCF 9개 결과와 광원 16개를 평균했다',50,454,570);
 dot(s,'Area light',792,196,14,C.gold);text(s,'Light label','광원 시점',826,177,280,36,18,C.deep);
 poly(s,'Occluder',[[743,298],[841,262],[906,335],[806,377]],C.pale,C.deep,2);
 line(s,'Receiver floor',[680,448],[1174,448],C.gray,3);dot(s,'Receiver',1034,448,6,C.red);
 arrow(s,'Light ray to receiver',[798,210],[1032,442],C.red,3,true);
 text(s,'Diagram label','가려진 표면',988,460,220,32,18,C.red);
 const gx=858,gy=520,z=[1,1,0,1,0,0,0,0,0];
 z.forEach((v,i)=>{shape(s,'PCF tap',gx+(i%3)*32,gy+Math.floor(i/3)*32,32,32,v?C.pale:C.bg,C.line,1);text(s,'PCF bit',String(v),gx+(i%3)*32,gy+Math.floor(i/3)*32+4,32,30,15,C.deep,false,'center');});
 text(s,'PCF result','3 / 9 = 0.33\n부분적으로 빛 도달',984,539,230,72,19,C.deep);
 foot(s,'PCF는 깊이를 평균하는 방식이 아니라 깊이 비교 결과를 평균한다. 면광원 16개 표본이 더 넓은 반그림자를 만든다.');
 note(s,['그림자 맵의 각 texel에는 광원에서 가장 먼저 보이는 불투명 표면의 깊이가 들어간다. 현재 표면이 그보다 뒤에 있으면 가려진 것이다.','bias는 수치 오차에 의한 자기 그림자 줄무늬를 완화하는 작은 보정이다. 표면 법선과 광원 방향에 따라 조절했다.','3×3 PCF는 9개 깊이 값을 먼저 섞는 것이 아니라 9개의 0/1 비교 결과를 평균한다. 도식의 3/9는 원리 설명용 숫자다.','PCF는 경계를 몇 texel 부드럽게 하는 기능이다. 실제로 넓게 퍼지는 반그림자는 면광원 위에 분산한 여러 광원 위치의 가시성을 평균해 근사했다.'],['HW4/code/lighting.py: shadow_visibility.','HW4/code/shadow_map.py: AreaShadowMaps.','HW4/code/main.py: light_positions.']);
}

// 17: form-factor radiosity and cached ceiling irradiance.
{
 const s=body('HW4 | Hemicube와 다중 간접광','반구를 다섯 면으로 나누어 보이는 패치를 읽고, 패치 사이의 빛 전달량을 누적했다');
 caption(s,'1. Hemicube로 보이는 패치 측정',50,163,585);
 const x=172,y=295,q=80;
 shape(s,'Hemicube top',x,y,q,q,C.pale,C.deep,2);
 shape(s,'Hemicube left',x-q,y,q,q,C.bg,C.deep,2);shape(s,'Hemicube right',x+q,y,q,q,C.bg,C.deep,2);
 shape(s,'Hemicube front',x,y-q,q,q,C.bg,C.deep,2);shape(s,'Hemicube back',x,y+q,q,q,C.bg,C.deep,2);
 [[x+12,y+12,54,40,C.red],[x-q+12,y+20,53,55,C.green],[x+q+10,y+10,65,38,C.gold]].forEach((v,i)=>shape(s,'Visible patch '+i,v[0],v[1],v[2],v[3],v[4]));
 text(s,'Hemicube labels','패치 ID 렌더링\n깊이 검사로 차폐',365,285,273,104,18.5,C.text);
 eq(s,'Fij ≈ Σ(보이는 texel의 ΔF)',50,495,556,58,21);
 text(s,'Form factor definition','Fij: i에서 보았을 때 j가 차지하는\n각도·방향의 가중 비율',50,571,558,69,18.5,C.muted);
 caption(s,'2. 반사된 빛을 다음 패치로 전달',668,163,550);
 box(s,'직접광을 받은 패치의 첫 반사 B⁽⁰⁾',668,222,546,66,C.pale);
 arrow(s,'First bounce',[941,288],[941,319],C.gray,2);
 box(s,'Bᵢ⁽ᵏ⁺¹⁾ = ρᵢ Σⱼ Fᵢⱼ Bⱼ⁽ᵏ⁾',668,319,546,66,C.bg,C.deep,22);
 arrow(s,'More bounces',[941,385],[941,418],C.gray,2);
 box(s,'4개 차수 누적 → 패치별 간접광',668,418,546,66,C.bg);
 text(s,'Bake explanation','천장은 32×32 수신점으로 별도 계산\n확산·정반사 맵을 만들어 프레임마다 참조',668,528,546,80,20,C.text);
 foot(s,'첫 반사 + 패치 사이 3회 추가 전달. 정반사 방향성은 별도 lobe로 근사했으며, 완전한 경로 추적 GI는 아니다.');
 note(s,['Hemicube는 표면 위쪽 반구를 위·앞·뒤·좌·우 다섯 시야로 덮는 방법이다. 각 texel에 보이는 패치 ID를 저장하고 기하학적인 가중치 ΔF를 더했다.','Form factor는 두 패치가 서로 바라보는 정도를 나타낸다. 단순한 화면 면적 비율이 아니라 거리·방향을 반영한 Hemicube 가중치를 사용한다.','패치의 확산 반사율 rho와 다른 패치의 outgoing radiance를 곱해 다음 차수의 반사를 구한다. 코드의 BOUNCE_COUNT=4는 첫 반사부터 네 차수이며 추가 전달은 세 번이다.','천장의 균일하지 않은 명암과 색 번짐을 위해 32×32 수신 위치에서 최종 gather 맵을 구했다. 직접 정반사 및 평면 반사와 역할을 구분해 중복을 줄였다.'],['HW4/code/hemicube.py: weights, HemicubeVisibility.','HW4/code/ceiling_bounce.py: BOUNCE_COUNT=4, CEILING_MAP_SIZE=32, solve.','HW4/code/shader.py: ceiling_indirect.']);
}

// 18: mirrored camera with explicit clipping and screen mapping.
{
 const s=body('HW4 | 대칭 카메라를 이용한 평면 반사','반사 광선을 개별 추적하는 대신, 평면 반대쪽 카메라에서 장면을 한 번 더 그렸다');
 const px=352;
 line(s,'Reflecting plane',[px,184],[px,590],C.purple,5);
 text(s,'Plane label','반사 평면\nn·x + d = 0',374,177,265,73,19,C.deep);
 dot(s,'Real camera',142,455,13,C.deep);text(s,'Camera label','원래 카메라 C',57,490,270,35,19,C.deep);
 dot(s,'Mirrored camera',562,455,13,C.gray);text(s,'Mirror camera label','대칭 카메라 C′',424,490,240,35,19,C.muted);
 dot(s,'Reflection point',px,344,7,C.red);
 poly(s,'Object triangle',[[100,288],[188,204],[242,310]],C.gold,C.deep,2);
 arrow(s,'Camera to plane',[155,448],[348,346],C.deep,3);
 arrow(s,'Plane to object',[348,342],[220,274],C.deep,3);
 line(s,'Mirrored sight line',[357,347],[550,449],C.gray,2,true);
 line(s,'Camera symmetry',[157,455],[547,455],C.line,2,true);
 eq(s,'C′ = C − 2(n·C + d)n',50,566,606,63,20.5);
 step(s,1,'카메라 위치·방향 대칭 변환','평면에 대해 시점을 뒤집고\n반사 표면과 바깥쪽을 clip했다',704,176,510);
 step(s,2,'반사 전용 HDR 텍스처 생성','주변 불투명체와 투명체를 렌더링\n자기 반사 텍스처의 재귀 참조 차단',704,324,510);
 step(s,3,'원래 표면에서 반사 영상 읽기','반사 VP로 UV 계산 후 mip 참조\n거칠기·Fresnel 가중치로 합성했다',704,477,510);
 foot(s,'카메라와 장면이 고정이면 반사 결과를 재사용했다. 평면에 유효한 근사이며 곡면 전체의 다중 반사는 계산하지 않는다.');
 note(s,['정규화된 법선 n과 거리 d를 가진 평면에 대해 카메라를 대칭 이동했다. 코드에서는 위치뿐 아니라 view matrix 전체에 대칭 행렬을 적용한다.','대칭 카메라에서 보는 대상과 원래 카메라의 반사상은 같은 투영 관계를 가진다. 반사하는 표면 자신과 평면의 바깥쪽은 clip해서 영상에 들어오지 않게 했다.','반사 텍스처는 HDR 형식과 mipmap을 사용한다. roughness에 따라 높은 mip 수준을 읽어 반사를 흐리게 하고 Fresnel에 따라 세기를 조절했다.','그림의 세로 평면은 원리 설명을 위한 일반 배치다. 실제 장면에서는 천장·양쪽 PVC 벽·상자 코팅 면의 평면에 같은 계산을 적용했다.'],['HW4/code/planar_reflection.py: mirror_matrix, capture, bind_material.','HW4/code/shader.py: planar_view_projection, textureLod, Fresnel 합성.']);
}

// 19: screen-space refraction and transparent shadow distance data.
{
 const s=body('HW4 | 화면 공간 굴절과 투과 그림자','카메라에서는 배경 UV를, 광원에서는 투과 두께를 구해 투명체 효과를 근사했다');
 caption(s,'카메라 경로: 배경을 어디에서 읽을까',50,165,560);
 box(s,'불투명 장면의 색·깊이 저장',50,224,550,62,C.pale);
 arrow(s,'Copy background',[325,286],[325,316],C.gray,2);
 box(s,'앞·뒷면 깊이로 매질 두께 추정',50,316,550,62);
 arrow(s,'Estimate thickness',[325,378],[325,408],C.gray,2);
 box(s,'굴절 방향의 투영 차이 → UV 이동',50,408,550,62);
 text(s,'Refraction safety','화면 밖·앞쪽 물체·실루엣 유출 검사\nFresnel 반사 + 흡수된 배경색 합성',50,516,550,83,20,C.text);
 caption(s,'광원 경로: 얼마나 빛이 통과할까',667,165,550);
 dot(s,'Light',706,254,15,C.gold);
 shape(s,'Transparent slab',827,216,102,207,C.pale);
 arrow(s,'Incoming light',[725,255],[1009,355],C.deep,3);
 dot(s,'Entry',827,291,6,C.red);dot(s,'Exit',929,327,6,C.red);
 text(s,'Entry label','입구',770,346,100,30,17,C.red);text(s,'Exit label','출구',930,368,100,30,17,C.red);
 line(s,'Receiver',[1009,332],[1159,396],C.gray,3);
 text(s,'Thickness label','매질 내부 거리 d',835,438,330,36,19,C.deep);
 eq(s,'T = (1−F입구)(1−F출구) exp(−σa d)',667,505,550,67,17.5);
 text(s,'Transmission explanation','광원별 앞·뒷면 깊이 맵으로 d를 구해\n바닥에 도달하는 직접광에 T를 곱했다',667,594,550,66,18.5,C.text);
 foot(s,'화면 공간 굴절은 배경 텍스처 이동 근사다. 화면에 없는 정보나 복잡한 굴절 차폐를 완전히 재현하지 못한다.');
 note(s,['카메라 광선과 굴절 방향으로 같은 두께를 진행한 두 점을 화면에 투영해 UV 차이를 구했다. 삼각형 ray marching으로 실제 배경 교차점을 찾지는 않는다.','물 앞·뒤의 컵을 나누고, 뒤쪽 컵을 먼저 합성한 배경을 저장한 뒤 물과 앞쪽 컵 순서로 그렸다. 현재 쓰는 텍스처를 동시에 읽지 않도록 별도의 배경 버퍼를 사용했다.','투과 그림자는 광원 시점의 입구·출구 거리를 사용한다. 물에서는 계면 Fresnel 손실과 RGB 흡수를 적용하고 컵에서는 얇은 벽의 광학 두께에 따른 감쇠를 적용했다.','수식은 물처럼 두 계면을 지나는 연결의 개념식이다. 이 경로는 직선 연결 기반 근사이며, 실제 굴절광이 모이는 caustics를 계산하지 않는다.'],['HW4/code/water_optics.py: WATER_FRAGMENT.','HW4/code/cup_optics.py: 배경 복사와 UV 변위.','HW4/code/transmission_shadow.py 및 lighting.py.']);
}

// 20: complete path loop, throughput, limits and roulette.
{
 const s=body('HW5 | 경로 추적 루프','카메라에서 출발한 경로를 따라 복사휘도 L과 경로 가중치 β를 갱신했다');
 const nodes=[['카메라 광선','L = 0, β = 1'],['가장 가까운 교차','BVH / 매질 내부 거리'],['직접광 누적','L += β × 직접광 추정'],['반사·굴절·산란','방향·매질·β 갱신']];
 nodes.forEach((v,i)=>{box(s,v[0],50+i*298,192,263,68,i===0?C.pale:C.bg);text(s,'Path detail',v[1],50+i*298,277,263,40,17.5,C.muted,false,'center');if(i<3)arrow(s,'Path progression',[316+i*298,227],[342+i*298,227],C.gray,2);});
 line(s,'Loop right',[1176,328],[1176,364],C.deep,2);line(s,'Loop bottom',[480,364],[1176,364],C.deep,2);arrow(s,'Loop back',[480,364],[480,327],C.deep,2);
 text(s,'Loop label','경로 종료까지 반복',502,332,340,32,18,C.deep,false,'center');
 eq(s,'β ← β × f(ωi, ωo) |n·ωi| / p(ωi)',50,409,685,65,23);
 text(s,'Throughput meaning','f: BSDF, p: 표본 방향의 확률 밀도\n샘플링 확률로 나누어 에너지의 기대값 유지',50,499,685,77,20,C.text);
 caption(s,'경로 종료 조건',797,414,410);
 text(s,'Termination','광원 도달 또는 장면 밖\n최대 깊이 24\n확산·체적 연장 한도 6\n깊이 4 이후 Russian roulette',797,464,418,155,19.5,C.text);
 foot(s,'확산 한도에 도달해도 가능한 광택·굴절 경로는 계속된다. Roulette로 살아남은 경로는 β를 생존 확률로 나눈다.');
 note(s,['beta는 현재 경로가 가져온 에너지의 가중치다. 일반 표면에서 BSDF 방향을 표본화한 뒤 f cos/p를 곱한다.','표면이 광원이면 beta에 발광량과 필요한 MIS 가중치를 곱해 누적하고 종료한다. 물체 표면이면 직접광을 먼저 추정하고 다음 방향을 선택한다.','유전체에서는 반사·굴절 분기 확률과 eta 제곱을 반영하고, 매질 내부에서는 거리 흡수와 체적 산란을 처리한다. 자세한 내용은 뒤의 투명체 페이지에 있다.','depth>=4에서 시행하는 Russian roulette의 생존 확률은 eta_scale로 보정한 경로 가중치 기반으로 .05~.95에 제한했다. 살아남으면 beta를 그 확률로 나눈다.','max_depth는 모든 상호작용의 반복 상한이다. diffuse_bounces는 확산과 체적 산란 연장 횟수의 상한이며 굴절 계면 통과 횟수와 같지 않다.'],['HW5/code/tracer.py: trace_path.','HW5/code/cuda_kernels.py: 동일한 경로 연산의 CUDA 구현.']);
}

// 21: NEE and MIS, both distributions in solid angle.
{
 const s=body('HW5 | 직접광 표본화와 MIS','광원 위치 표본과 BSDF 방향 표본을 조합해 작은 광원과 날카로운 반사의 분산을 줄였다');
 shape(s,'Area emitter',190,194,310,25,C.gold,C.deep,1);
 text(s,'Light label','면광원',292,153,160,31,18,C.deep);
 dot(s,'Surface point',345,452,7,C.deep);line(s,'Surface tangent',[86,480],[601,480],C.gray,3);
 arrow(s,'NEE path',[345,447],[247,220],C.purple,4);arrow(s,'BSDF path',[345,447],[450,220],C.green,4);
 text(s,'NEE label','광원 위치를 선택\n연결 후 차폐 검사',57,295,228,80,18.5,C.purple);
 text(s,'BSDF label','BSDF 방향을 선택\n광원에 닿으면 누적',431,318,225,80,18.5,C.green);
 eq(s,'pL(ω) = 거리² / (광원 면적 × cosθL)',50,526,607,62,18.5);
 text(s,'PDF note','두 PDF를 같은 입체각 기준으로 맞췄다',50,610,605,34,19,C.muted);
 step(s,1,'광원을 직접 뽑는 NEE','첫 표면은 4개 위치, 이후 표면은 1개\nf × Le × 투과율 × cosθ / pL 계산',704,168,510);
 step(s,2,'BSDF 경로가 광원에 닿는 경우','같은 직접광을 두 번 세지 않도록\n이전 BSDF PDF와 광원 PDF를 비교',704,317,510);
 eq(s,'wL = (M pL)² / [(M pL)² + pB²]',704,483,510,66,18.5);
 text(s,'MIS explanation','Power heuristic으로 가중 평균\n잘 표본화하는 전략에 더 큰 가중치',704,578,510,73,19.5,C.text);
 foot(s,'M은 광원 표본 수, pB는 BSDF 방향의 PDF다. 매끈한 계면과 GGX 유전체는 별도의 BSDF 경로만 사용했다.');
 note(s,['NEE는 next-event estimation이다. 표면에서 광원 위의 위치를 직접 선택해 빛이 도달하는지 검사한다. 작은 광원을 우연히 맞힐 때까지 기다리는 것보다 효율적이다.','면광원 위의 균일 면적 PDF를 입체각 PDF pL=distance²/(A cos thetaL)로 바꾼다. BSDF PDF와 단위가 같아야 MIS 비교가 가능하다.','M개의 광원 표본에는 M pL을 사용한다. BSDF 표본 하나가 광원에 닿을 때는 상보적인 power heuristic 가중치를 사용한다.','BSDF 표본이 표면에서 바로 광원에 도달하는 것은 직접광 경로다. 광원 위치 표본만 직접광이고 BSDF 표본은 항상 간접광이라고 구분하면 틀린 설명이다.','본 구현에서 거친 GGX 유전체까지 포함한 투명 계면의 연장은 BSDF-only다. 이 계면의 광원 도달에 일반 표면의 MIS 보정을 억지로 적용하지 않았다.'],['HW5/code/tracer.py: light_pdf, bsdf_pdf, power_heuristic.','HW5/code/sampling.py: bsdf_pdf.','HW5/code/cuda_kernels.py: MIS 구현.']);
}

// 22: explicit solid cup geometry, wet contact and nested IOR.
{
 const s=body('HW5 | 두께가 있는 컵과 중첩 매질','컵을 단일 alpha 표면으로 처리하지 않고, 안팎 경계와 매질 스택을 따라 추적했다');
 caption(s,'컵 벽 단면과 경로 예시',50,165,586);
 shape(s,'Plastic outer shell',202,243,86,274,C.pale,C.deep,2);
 shape(s,'Water interior',288,354,293,163,'#DBEAF0');
 poly(s,'Meniscus',[[288,336],[305,347],[335,354],[581,354]],'none',C.deep,3,false);
 text(s,'Air label','공기\n1.000',65,273,125,67,18,C.muted);
 text(s,'Plastic label','플라스틱\n1.49',193,549,151,71,18,C.deep);
 text(s,'Water label','물 1.333',404,445,190,34,19,C.deep);
 arrow(s,'Air ray',[83,391],[202,407],C.red,3);arrow(s,'Plastic ray',[202,407],[288,416],C.red,3);arrow(s,'Water ray',[288,416],[511,465],C.red,3);
 line(s,'Contact callout',[305,344],[462,266],C.gray,2);text(s,'Meniscus label','곡면 메니스커스\n연속된 접촉선',405,192,235,74,19,C.deep);
 step(s,1,'계면에서 현재 IOR 확인','진입·이탈 여부와 매질 스택으로\n입사 굴절률 ni, 투과 굴절률 nt 결정',702,166,512);
 eq(s,'ni sinθi = nt sinθt',702,305,512,61,23);
 step(s,2,'Fresnel 확률로 반사·굴절 선택','굴절 가능하면 스택과 β를 갱신\n임계각을 넘으면 전반사만 선택',702,399,512);
 text(s,'Geometry details','컵 벽 약 0.75~1.0 mm, 바닥 약 0.72 mm\n메니스커스 높이 약 1.2 mm, 폭 약 2.8 mm',702,574,512,71,17.5,C.muted);
 foot(s,'단면은 원리 설명을 위해 두께를 과장했다. 굴절 경로에는 (ni/nt)², 매질 내부 이동에는 RGB Beer–Lambert 흡수를 적용했다.');
 note(s,['Cup geometry는 원통 외벽만 만드는 코드가 아니다. 바깥 프로파일과 안쪽 프로파일을 회전시켜 옆면, 바닥, 입구를 연결한 닫힌 얇은 고체를 만든다.','물은 컵 안쪽 반경에 맞춰 만들고, 컵 벽 근처 수면을 곡면으로 올려 메니스커스를 만들었다. 겉보기 밝은 접촉선은 법선 변화에 따른 반사와 굴절 경로에서 발생한다.','단위 하나는 약 100 mm로 해석했다. 제시한 mm는 측정값이 아니라 모델 파라미터의 환산값이다.','굴절률은 공기 1, 플라스틱 1.49, 물 1.333이다. 공기에서 물로 한 번만 들어가는 것으로 단순화하지 않고 중첩 경계를 매질 스택으로 추적한다.','젖은 접촉부는 매우 작은 중첩을 둔다. 현재 활성 매질 아래의 경계를 이탈할 때는 스택의 소속만 갱신해 가짜 이중 계면을 줄였다.','Fresnel은 정확한 유전체 공식을 사용했다. 전반사 여부를 검사하고 투과 경로의 radiance 변환으로 eta 비율의 제곱을 반영했다.'],['HW5/code/cup_geometry.py.','HW5/code/water_surface.py.','HW5/code/tracer.py: medium_transition, update_media.','HW5/code/sampling.py: dielectric.','HW5/code/scene.json: geometry, plastic, water.']);
}

// 23: material phenomena, surface vs volume.
{
 const s=body('HW5 | 거친 계면과 플라스틱 내부 산란','표면의 미세한 요철과 매질 내부의 방향 전환을 서로 다른 확률 과정으로 구현했다');
 caption(s,'표면: GGX 미세면 법선 표본화',50,164,562);
 poly(s,'Microfacet profile',[[60,326],[127,302],[187,337],[253,301],[320,333],[388,305],[454,333],[520,301],[600,327]],'none',C.deep,3,false);
 arrow(s,'Incident direction',[219,208],[290,315],C.gray,3);
 [[234,211],[333,200],[400,242]].forEach((p,i)=>arrow(s,'Sampled reflected direction '+i,[290,315],p,C.purple,2));
 text(s,'Surface process','보이는 GGX 법선을 표본화\n그 법선에서 Fresnel 반사·굴절\nSmith G/G1 가중치로 차폐 보정',50,393,555,123,20,C.text);
 eq(s,'현재 플라스틱 거칠기 α = 0.006',50,558,555,65,21);
 caption(s,'체적: 자유 이동 거리와 등방 산란',668,164,550);
 shape(s,'Plastic volume',691,229,491,146,C.bg,C.line,1);
 const pts=[[713,280],[829,304],[906,255],[1020,337],[1160,287]];
 pts.slice(1).forEach((p,i)=>{arrow(s,'Scattering path '+i,pts[i],p,C.green,2.6);if(i<3)dot(s,'Scattering event '+i,p[0],p[1],6,C.green);});
 eq(s,'s = −ln(1−u) / σs',668,405,550,63,23);
 text(s,'Volume process','다음 표면까지의 거리 t와 비교\ns < t이면 내부에서 방향 변경\n등방 산란 PDF = 1/(4π), σs = 12',668,496,550,131,20,C.text);
 foot(s,'체적 산란은 렌더링 중의 광경로 계산이다. 플라스틱 경계에는 작은 확산 반사 성분도 혼합했다.');
 note(s,['왼쪽은 표면에서 일어나는 현상이다. 거칠기에 따른 GGX visible normal을 뽑아 해당 미세면에서 반사·굴절을 계산한다. 마스킹과 섀도잉은 Smith G/G1 가중치로 반영했다.','오른쪽은 플라스틱 내부에서의 체적 산란이다. 산란 계수 sigma_s로부터 지수 분포의 자유 이동 거리를 뽑고, 다음 표면보다 먼저 사건이 발생하면 구 전체에서 균일한 새 방향을 선택한다.','산란 시점의 직접광을 추정하고, 매질을 진행한 거리에 비례하는 RGB 흡수는 별도로 곱했다. 이 과정은 렌더 결과를 블러하는 denoising과 다르다.','경계에서 아주 작은 확산 혼합 성분 0.035도 사용했다. sigma_s만 0으로 둔 비교에서 이 경계 성분과 표면 거칠기는 남아 있으므로 완전히 매끈한 유리 비교가 아니다.'],['HW5/code/rough_dielectric.py: visible_ggx_normal, ggx_sample_weight.','HW5/code/volume.py: free_flight, isotropic_direction.','HW5/code/tracer.py: 매질 산란 및 유전체 계면.','HW5/code/scene.json: plastic roughness=.006, scattering=12, diffuse=.035.']);
}

// 24: both anti-aliasing and path-integral convergence, using one archived experiment.
{
 const s=body('HW5 | Supersampling과 노이즈 감소','픽셀 내부 위치뿐 아니라 광원·반사·산란의 난수도 바꾸며 여러 경로를 평균했다');
 const keys=['spp_16','spp_128','spp_1024'];
 [16,128,1024].forEach((n,i)=>{caption(s,`${n} spp`,50+i*398,164,365);image(s,keys[i],50+i*398,211,365,274);});
 eq(s,'픽셀 색 = (L₁ + L₂ + … + LN) / N',50,524,645,64,22);
 text(s,'Scaling','N을 4배로 늘리면\n표준오차는 대략 1/2, 시간은 약 4배',747,532,465,86,21,C.deep);
 text(s,'Final setting','최종 결과: 2560×1920, 32768 spp\n거의 같은 경로를 여러 번 반복하지 않도록 표본 위치를 분산했다',50,611,1160,59,18.5,C.text);
 foot(s,'SPP 비교는 보고서의 같은 개발 장면·320×240 실험이다. 현재 최종 재질과 일부 값이 다르다. 세 영상 모두 denoising 미적용.');
 note(s,['한 픽셀당 여러 카메라 표본의 radiance를 평균한 것이 spp다. 각 경로에서는 광원 위치, 표면 BSDF, 매질 산란 등도 무작위로 표본화한다.','카메라 위치만 픽셀 중심에 고정해도 조명 난수는 평균할 수 있지만, 경계의 점유율은 평균되지 않아 계단이 남는다. 14쪽이 이 차이를 보여준다.','완전제곱 spp에는 픽셀 내부의 정사각형 stratification을 사용하고, 그렇지 않은 수에는 x 난수와 y radical-inverse jitter를 사용했다.','독립적인 유한 분산 표본이라는 일반적인 가정에서 표준오차는 1/sqrt(N)로 감소한다. 어려운 반사나 낮은 확률의 경로에는 시각적 수렴이 더 느릴 수 있다.','픽셀 수를 16배, spp를 2배 늘리면 총 표본 수는 32배다. 고정 오버헤드와 경로 길이 차이를 제외하면 시간도 대략 비례한다.'],[S5+', p.12, spp 16/128/1024 실험 그림.','HW5/code/tracer.py: render_pixel.','HW5/code/sampling.py: radical_inverse.']);
}

// 25: SAH, not an unexplained tree cartoon.
{
 const s=body('HW5 | 12-bin SAH로 BVH 분할','삼각형을 두 묶음으로 나눌 때, 광선이 들어갈 확률과 내부 검사량의 곱을 작게 만들었다');
 text(s,'SAH step 1','1. 삼각형 AABB의 중심을 한 축 기준으로 12칸에 분류',50,163,1158,39,21,C.deep,true);
 const x0=62,bw=95,y=230,counts=[1,2,1,0,0,0,0,0,1,1,2,0];
 counts.forEach((n,i)=>{shape(s,'SAH bin '+i,x0+i*bw,y,bw,94,i<6?'#EDF0FA':'#F7F2E5',C.line,1);for(let j=0;j<n;j++)dot(s,'Triangle AABB center',x0+i*bw+35+j*26,y+48,7,i<6?C.purple:C.gray);text(s,'Bin index',String(i+1),x0+i*bw,y+105,bw,29,16,C.muted,false,'center');});
 line(s,'Selected boundary',[x0+6*bw,y-14],[x0+6*bw,y+94],C.red,4);
 text(s,'Left children','왼쪽 묶음 4개',94,368,466,34,19,C.purple,false,'center');text(s,'Right children','오른쪽 묶음 4개',700,368,466,34,19,C.gray,false,'center');
 text(s,'SAH step 2','2. 각 경계에서 두 자식의 비용 계산',50,431,651,38,21,C.deep,true);
 eq(s,'C = AL NL + AR NR',50,486,603,63,24);
 text(s,'SAH definitions','A: 자식 AABB의 표면적   N: 삼각형 수\n큰 상자·많은 삼각형 조합에 높은 비용',50,571,603,71,18.5,C.text);
 text(s,'SAH step 3','3. 가장 작은 비용의 경계로 분할',711,431,504,38,21,C.deep,true);
 text(s,'SAH explanation','x·y·z 각 11개 경계를 비교\n선택한 경계는 자식 2개를 생성\n묶음마다 반복, leaf는 4개 이하',711,489,504,125,20,C.text);
 foot(s,'12개 bin은 후보를 빨리 평가하는 임시 분류다. 자식이 12개 생기는 구조가 아니다. 그림은 실제 분할 위치를 보인 것이 아닌 개념 예시다.');
 note(s,['한 부모 노드 안에서 삼각형을 어느 기준으로 둘로 나눌지 고르는 문제다. 삼각형 AABB 중심의 x 좌표 범위를 12칸으로 나누고 각 삼각형을 한 칸에 넣는다.','각 bin에는 개수와 포함된 삼각형 전체의 AABB를 저장한다. 왼쪽부터 누적, 오른쪽부터 누적하면 11개 경계의 A_L N_L + A_R N_R을 빠르게 구할 수 있다.','큰 자식 AABB는 광선이 걸릴 가능성이 크고, 삼각형이 많은 자식은 들어간 뒤의 검사 비용이 크다. 이 둘을 표면적과 개수의 곱으로 근사하는 것이 SAH다.','x,y,z 각각 최대 11개 경계를 비교해 가장 낮은 비용으로 두 자식을 만든다. 12개 bin 자체가 최종 트리의 자식 노드가 되는 것은 아니다.','고정된 부모의 표면적과 공통 상수는 후보 비교에 영향을 주지 않아 생략했다. 이 구현은 leaf 비용과의 비교로 조기 종료하는 형태는 아니며 leaf 4개 이하를 기본 종료 조건으로 사용한다.','중심 좌표가 모두 같으면 안정 정렬 후 절반으로 나눈다. 깊이 60의 안전 제한도 있다. 최종 장면은 12196개 삼각형, 7667개 노드, 최대 깊이 19다.'],['HW5/code/bvh.py: build_bvh.','최종 장면 통계: HW5/code/outputs/rendered_cornell_box.json.','PBRT 4e, Bounding Volume Hierarchies. https://pbr-book.org/4ed/Primitives_and_Intersection_Acceleration/Bounding_Volume_Hierarchies']);
}

// 26: near-first traversal, current closest t, stack, actual record.
{
 const s=body('HW5 | BVH의 가까운 노드 우선 탐색','큰 경계 상자부터 검사하고, 이미 찾은 교차점보다 먼 영역은 건너뛰었다');
 shape(s,'Root AABB',100,204,495,321,'none',C.gray,2);
 shape(s,'Near AABB',132,277,175,208,'none',C.purple,3);shape(s,'Far AABB',376,239,177,208,'none',C.line,3);
 poly(s,'Near triangle',[[167,322],[253,337],[209,451]],C.pale,C.deep,2);
 poly(s,'Far triangle',[[404,289],[516,342],[431,410]],C.bg,C.gray,2);
 arrow(s,'Query ray',[52,393],[590,331],C.red,3);
 dot(s,'Nearest intersection',231,373,7,C.red);
 text(s,'Near hit label','tmin 갱신',116,535,245,36,19,C.red);
 text(s,'Far prune label','더 먼 AABB는 생략',358,470,264,57,18,C.muted);
 text(s,'Ray label','광선',50,332,113,34,18,C.red);
 step(s,1,'AABB slab 교차 검사','세 축의 진입·이탈 구간을 겹쳐\n노드에 들어가는 거리 tnear 계산',701,169,513);
 step(s,2,'가까운 자식부터 방문','스택에는 먼 자식을 먼저 넣고\n가까운 자식을 다음에 처리했다',701,313,513);
 step(s,3,'leaf에서 삼각형 검사','Möller–Trumbore로 t·u·v 계산\n최근접 거리보다 먼 노드와 hit 제거',701,457,513);
 foot(s,'최종 장면: 12,196개 삼각형 → 7,667개 BVH 노드, 최대 깊이 19. 동일 거리의 교차는 삼각형 ID로 안정적으로 선택했다.');
 note(s,['각 AABB는 그 노드의 모든 삼각형을 포함한다. 경계 상자를 맞히지 못하면 안의 삼각형 전체를 검사할 필요가 없다.','slab 방법은 x,y,z 각 축의 유효 거리 구간을 겹쳐 진입·이탈 거리를 구한다. 현재 가장 가까운 hit 거리를 상한으로 전달한다.','두 자식을 모두 맞히면 진입 거리가 짧은 자식부터 처리한다. LIFO 스택에는 먼 자식을 먼저 넣는다. 가까운 hit를 일찍 찾으면 far 상한이 작아져 뒤의 검사를 더 줄일 수 있다.','leaf의 삼각형 검사는 양면 Möller–Trumbore를 사용하며 barycentric u,v로 법선과 UV를 보간한다.','FP32에서 BVH 경계 변환 시 nextafter로 바깥쪽에 보수적으로 확장해 얇은 경계 누락을 줄였다. 그림의 상자와 삼각형은 2차원 도식이다.'],['HW5/code/bvh.py: aabb_hit, triangle_hit, intersect.','HW5/code/cuda_backend.py: upload_scene.','HW5/code/cuda_kernels.py: 스택 기반 탐색.']);
}

// 27: native charts and concrete GPU scheduling.
{
 const s=body('HW5 | CUDA 병렬화와 가속 효과','Python에서 장면을 준비하고, Numba가 컴파일한 CUDA 커널이 픽셀별 경로를 병렬 계산했다');
 const pipeline=[['CPU 준비','장면 배열 + BVH'],['GPU 업로드','FP32 경로 자료'],['픽셀 병렬 계산','1 thread / pixel'],['표본 누적','FP64 RGB 합계']];
 pipeline.forEach((v,i)=>{box(s,v[0],50+i*299,174,260,58,i===2?C.pale:C.bg);text(s,'CUDA stage detail',v[1],50+i*299,245,260,32,17,C.muted,false,'center');if(i<3)arrow(s,'CUDA flow',[315+i*299,204],[342+i*299,204],C.gray,2);});
 text(s,'CUDA scheduling','타일 131072 pixels, block 64 threads  |  pass 128 spp를 내부 8 spp 묶음으로 나누어 실행',50,300,1164,41,18.5,C.deep);
 const chartSpecs=[{x:50,title:'BVH 사용 전후 | CPU',cats:['순차 검사','BVH'],vals:[1.663451,.035113],max:2.1,ratio:'약 47.37배',detail:'128×96, 4 spp, depth 12, CPU 12 workers'},{x:688,title:'CPU와 CUDA',cats:['CPU FP64','CUDA FP32'],vals:[5.520898,1.431599],max:6.8,ratio:'약 3.86배',detail:'320×240, 64 spp, depth 24, RTX 4060'}];
 chartSpecs.forEach(({x,title:tt,cats,vals,max,ratio,detail})=>{
  caption(s,tt,x,362,530);
  const chart=s.charts.add('bar',{position:{left:x,top:412,width:526,height:159},categories:cats,series:[{name:'렌더 계산 시간 (초)',values:vals,valuesFormatCode:'0.000000',fill:C.purple,points:[{idx:0,fill:C.gray},{idx:1,fill:C.purple}]}],hasLegend:false,barOptions:{direction:'bar',grouping:'clustered',gapWidth:80},xAxis:{visible:true,textStyle:{typeface:FONT,fontSize:'14pt',fill:C.text},majorGridlines:null,line:{fill:'none',width:0}},yAxis:{visible:false,min:0,max,majorGridlines:null,line:{fill:'none',width:0}},dataLabels:{showValue:true,numberFormatCode:'0.000" s"',numberFormatSourceLinked:false,position:'outEnd',textStyle:{typeface:FONT,fontSize:'14pt',fill:C.text}},chartFill:'none',chartLine:{fill:'none',width:0},plotAreaFill:'none',plotAreaLine:{fill:'none',width:0}});
  applyPresentationChartFont(chart,{fontFamily:FONT});
  text(s,'Speedup annotation',ratio,x,578,530,40,23,C.deep,true);text(s,'Chart condition',detail,x,627,550,29,13,C.muted);
 });
 foot(s,'보고서의 개발 중 소형 장면에서 3회 측정한 렌더 시간 중앙값. JIT·BVH 구축 시간 제외. 현재 최종 재질의 전체 렌더 속도를 뜻하지 않는다.');
 note(s,['CPU에서 장면 배열과 BVH를 만들고 GPU에 올린다. CUDA 커널 한 thread는 한 픽셀의 경로를 계산하고 해당 픽셀의 누적 배열에만 쓴다.','선택한 GPU 타일은 동시에 처리하는 픽셀 구간이다. 영상 해상도나 spp를 바꾸지 않고 커널 작업량과 메모리 사용 범위를 조절한다. block은 64 threads를 사용했다.','pass_spp 128은 진행 저장 단위다. 커널 하나가 128 spp 전체를 한 번에 처리하는 것은 아니며 내부의 samples_per_launch 기본값 8로 나누고 타일을 순회한다.','경로와 기하 자료는 FP32, RGB 누적 합계는 FP64를 사용했다. 인터페이스 교차의 기하 법선·원점 offset·중첩 매질 처리와 보수적인 BVH 경계로 FP32 경계 문제를 줄였다.','왼쪽: BVH 0.0351125000161초, brute force 1.6634505999973초. 동일 seed·교차식, 12 workers, 3회 교대 실행의 중앙값. BVH 구축은 약 0.9051008초로 별도다.','오른쪽: CPU 5.5208977초, CUDA 1.4315986초. 깊이 24, 확산 한도 6, 광원 표본 4, tile 131072, block 64 조건이다. 차트에는 여섯 자리 소수로 반올림한 값을 입력했다.','최종 2560×1920·32768 spp의 현재 재질 파일은 render_seconds 약 5시간 8분, 체크포인트 등을 포함한 elapsed_seconds 약 5시간 13분을 기록했다. 이 소형 실험의 배율과 별개의 기록이다.'],[S5+', p.10, BVH 및 CPU/CUDA 실험.', 'HW5/code/cuda_backend.py: upload_scene, render_cuda.','HW5/code/cuda_kernels.py: build_kernel.','HW5/code/outputs/rendered_cornell_box.json: 최종 실행 기록.']);
}

const out=path.join(DIR,'candidate_raw.pptx');
await(await PresentationFile.exportPptx(presentation)).save(out);
await fs.writeFile(path.join(DIR,'deck_model.json'),(await presentation.inspect({kind:'slide,textbox,chart,notes',maxChars:400000})).ndjson);
await fs.writeFile(path.join(DIR,'comparison_index.json'),JSON.stringify(comparisonIndex,null,2));
console.log(JSON.stringify({output:out,slides:presentation.slides.items.length,fonts:FONT,nativeCharts:2}));
