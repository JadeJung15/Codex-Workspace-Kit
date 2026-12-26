// Run the generated desktop instructions against synthetic app responses, offline.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {execFileSync} = require("node:child_process");
const root = path.resolve(__dirname, "..");
const temp = fs.realpathSync(require("node:os").tmpdir());
const scratch = fs.mkdtempSync(path.join(temp,"sidebar-"));
const label = "🖥️ 시스템 관리";
const key = "codex:thread:local:current";
function install(sidebar) {
    const dest = path.join(scratch,sidebar ? "enabled" : "default");
    execFileSync("python",["-I","-B",path.join(root,"kit.py"),"init",dest,...(sidebar?["--sidebar"]:[])]);
    return fs.readFileSync(path.join(dest,"AGENTS.md"),"utf8");
}
async function check(program, kind, want, calls) {
    const ops = [];
    const me = {id:"current",hostId:"local",title:"업데이트해줘"};
    const section = {name:kind==="unicode"?"🖥  시스템 관리 ":label,sectionId:"sys",itemKeys:[]};
    const data = {threads:[{id:"source",hostId:"local"},me],sections:[section],pinnedThreads:[]};
    if (kind==="duplicate") data.sections.push({name:"🖥 시스템 관리",sectionId:"other",itemKeys:[]});
    if (kind==="missing") data.sections=[];
    if (kind==="noId") delete section.sectionId;
    if (kind==="pinned") data.pinnedThreads=[me];
    if (kind==="placed") data.sections.push({name:"Other",sectionId:"other",itemKeys:[key]});
    if (kind==="otherHost") me.hostId="remote";
    if (kind==="manual") me.hasCustomTitle=true;
    const result = value => kind==="structured" ? {structuredContent:value} : {content:[{text:JSON.stringify(value)}]};
    const tools = {
        exec_command:async () => ({output:"current\r\n",exit_code:0}),
        mcp__codex_app__list_threads:async ({mode,limit})=>{
            assert.equal(mode,"recent");
            ops.push("read"+limit);
            if (kind==="readError") return {isError:true};
            return result(kind==="retry" && limit===8 ? {...data,threads:[data.threads[0]]} : data);
        },
        mcp__codex_app__set_thread_title:async args=>{
            ops.push("title");
            assert.deepEqual(Object.keys(args),["title"]);
            assert.equal(args.title,label+" · 키트 업데이트");
            me.title=args.title;
            return result({threadId:kind==="wrongId"?"source":"current"});
        },
        mcp__codex_app__move_thread_to_sidebar_section:async args=>{
            ops.push("move");
            assert.deepEqual({...args},{threadId:"current",sectionId:"sys",hostId:"local",source:"codex"});
            if (kind!=="verifyMissing") section.itemKeys.push(key);
            return result({success:true});
        }
    };
    const reply = await vm.runInNewContext("(async()=>{"+program+"\nreturn await placeSidebar(label,'키트 업데이트')})()",{tools,label},{timeout:2000});
    assert.equal(reply,want,kind);
    assert.equal(ops.join(","),calls,kind);
}
async function main(){
    assert(!install(false).includes("placeSidebar"));
    const block=install(true).split("```js\n")[1]?.split("\n```")[0];
    assert(block,"Missing executable sidebar instructions");
    const program=block.slice(0,block.lastIndexOf("text(await placeSidebar("));
    for (const kind of ["text","structured","unicode"]) await check(program,kind,"ok","read8,title,move,read8");
    await check(program,"retry","ok","read8,read50,title,move,read8,read50");
    for (const kind of ["duplicate","missing","noId"]) await check(program,kind,"section","read8");
    for (const kind of ["pinned","placed","manual"]) await check(program,kind,"protected","read8");
    await check(program,"otherHost","thread","read8,read50");
    await check(program,"wrongId","title","read8,title");
    await check(program,"verifyMissing","verify","read8,title,move,read8");
    await check(program,"readError","read","read8");
    // Temporary branch protection probe. This change will not be merged.
    assert.fail("Intentional single-check failure for branch protection verification");
    console.log("Default mode and 14 desktop scenarios passed.");
}
main().finally(()=>{
    assert.equal(path.dirname(fs.realpathSync(scratch)), temp);
    assert(path.basename(scratch).startsWith("sidebar-"));
    fs.rmSync(scratch,{recursive:true,force:true});
});
