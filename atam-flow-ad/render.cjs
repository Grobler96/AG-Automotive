const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const dir=process.argv[2];fs.mkdirSync(dir,{recursive:true});
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+process.argv[3]);const fps=30,n=15*fps;
for(let i=0;i<n;i++){await p.evaluate(t=>render(t),i/fps);await p.screenshot({path:`${dir}/f${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:95});}
await b.close();})();
