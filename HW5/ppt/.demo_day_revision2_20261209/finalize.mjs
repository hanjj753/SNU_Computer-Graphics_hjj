import fs from 'node:fs/promises';
import path from 'node:path';
import {constants} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath,pathToFileURL} from 'node:url';
process.env.RUNTIME_NODE_MODULES='C:/Users/Han/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
process.env.RUNTIME_NODE=process.execPath;process.env.PYTHONIOENCODING='utf-8';
const DIR=path.dirname(fileURLToPath(import.meta.url));
const SKILL='C:/Users/Han/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations';
const {finalizePresentation}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')));
const referencePath=path.join(path.dirname(DIR),'.demo_day_build_20261209','theme_seed.pptx');
const validatedPath=path.join(DIR,'validated_checked','HW4_HW5_Demo_Day_초안2.pptx');
await fs.mkdir(path.dirname(validatedPath),{recursive:true});
const result=await finalizePresentation({workspaceDir:path.dirname(DIR),candidatePath:path.join(DIR,'candidate_portable.pptx'),finalPath:validatedPath,
 pythonExecutable:'C:/Users/Han/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',
 integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--cover-role','none'],
 coverOmissionRequestQuote:'처음에 제목 페이지는 없애주고',
 requiredNativeChartOwnerSlides:[27],requiredNativeTableOwnerSlides:[],
 fontPolicy:{basis:'reference',families:['NanumGothic'],referencePath,referenceSha256:createHash('sha256').update(await fs.readFile(referencePath)).digest('hex')},
 materializeLiteralChartWorkbooks:true,
 chartSources:{'ppt/charts/chart1.xml':'HW5 Report_2024-10189-한재준_수정4.pdf, p.10. 개발 중 소형 장면, 3회 렌더 시간 중앙값, 단위 초. 해당 슬라이드 발표자 노트에 조건과 원래 측정값을 기록했다.','ppt/charts/chart2.xml':'HW5 Report_2024-10189-한재준_수정4.pdf, p.10. 개발 중 소형 장면, 3회 렌더 시간 중앙값, 단위 초. 해당 슬라이드 발표자 노트에 조건과 원래 측정값을 기록했다.'},
 verifyArtifactToolImport:true,receiptPath:path.join(DIR,'validation_receipt_final.json')});
console.log(JSON.stringify({finalPath:result.finalPath,finalSha256:result.finalSha256,byteCount:result.byteCount,packageIntegrity:result.packageIntegrity.status,layoutFindings:result.presentationLayout.finding_count}));
const delivery=path.join(path.dirname(DIR),'HW4_HW5_Demo_Day_초안2.pptx');
const previousHash=createHash('sha256').update(await fs.readFile(delivery)).digest('hex');
if(previousHash!=='c2323c1c6c4192ffff39c38eec2223655fa0345d0a04935ae41416833e953c75')throw Error('Unexpected existing delivery file; refusing to replace');
await fs.copyFile(validatedPath,delivery);
