import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {constants} from 'node:fs';
import {fileURLToPath,pathToFileURL} from 'node:url';
process.env.RUNTIME_NODE_MODULES='C:/Users/Han/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
process.env.RUNTIME_NODE=process.execPath;
process.env.PYTHONIOENCODING='utf-8';
const DIR=path.dirname(fileURLToPath(import.meta.url));
const SKILL='C:/Users/Han/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations';
const {finalizePresentation}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')));
const referencePath=path.join(DIR,'theme_seed.pptx');
const validatedPath=path.join(DIR,'validated','HW4_HW5_Demo_Day_초안1.pptx');
await fs.mkdir(path.dirname(validatedPath),{recursive:true});
const result=await finalizePresentation({
 workspaceDir:path.dirname(DIR),candidatePath:path.join(DIR,'candidate_portable.pptx'),
 finalPath:validatedPath,
 pythonExecutable:'C:/Users/Han/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',
 integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry'],
 requiredNativeChartOwnerSlides:[11],requiredNativeTableOwnerSlides:[],
 fontPolicy:{basis:'reference',families:['NanumGothic'],referencePath,referenceSha256:createHash('sha256').update(await fs.readFile(referencePath)).digest('hex')},
 materializeLiteralChartWorkbooks:true,
 chartSources:{
  'ppt/charts/chart1.xml':'HW5 Report_2024-10189-한재준_수정4.pdf, p.10. 개발 중 소형 장면의 3회 렌더 시간 중앙값, 단위 초. 각 차트의 조건은 해당 슬라이드 발표자 노트에 기록.',
  'ppt/charts/chart2.xml':'HW5 Report_2024-10189-한재준_수정4.pdf, p.10. 개발 중 소형 장면의 3회 렌더 시간 중앙값, 단위 초. 각 차트의 조건은 해당 슬라이드 발표자 노트에 기록.',
 },
 verifyArtifactToolImport:true,
 receiptPath:path.join(DIR,'validation_receipt.json'),
});
console.log(JSON.stringify(result,null,2));
await fs.copyFile(validatedPath,path.join(path.dirname(DIR),'HW4_HW5_Demo_Day_초안1.pptx'),constants.COPYFILE_EXCL);
