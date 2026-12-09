import fs from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {PresentationFile,FileBlob} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load(fileURLToPath(new URL('./theme_seed.pptx',import.meta.url))));
console.log('masters',p.masters.items.map(x=>({id:x.id,name:x.name,shapes:x.shapes.items.length})));
console.log('layouts',p.layouts.items.map(x=>({id:x.id,name:x.name,slots:x.placeholders.getAll().map(s=>({name:s.name,index:s.placeholderIndex,type:s.placeholderType}))})));
console.log('slides',p.slides.items.length,'size',p.slides.items[0].size);
console.log('notesHelperAvailable');
await fs.writeFile(new URL('./theme_import_inspection.json',import.meta.url),(await p.inspect({kind:'layout',maxChars:30000})).ndjson);
