const {spawnSync}=require("node:child_process"); const fs=require("node:fs");
const args=process.argv.slice(2); const out=args.shift(); const timeout=Number(args.shift());
const r=spawnSync("D:/嘉立创/lceda-pro/lceda-pro.exe",args,{encoding:"utf8",timeout,maxBuffer:10485760});
fs.writeFileSync(out,r.stdout||""); console.error(r.stderr||"");
console.log("status",r.status,"stdout_len",(r.stdout||"").length);
try{const j=JSON.parse(r.stdout); console.log(JSON.stringify({ok:j.ok,value:j.value,error:j.error}));}catch(e){console.log((r.stdout||"").slice(0,1000));}
