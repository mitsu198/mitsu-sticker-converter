import { createServer } from "node:http";
import worker from "./worker.js";
const entries=new Map();
globalThis.caches={default:{
 async match(request){const key=typeof request==="string"?request:request.url;const item=entries.get(key);if(!item||item.expires<=Date.now()){entries.delete(key);return undefined;}return item.response.clone();},
 async put(request,response){const key=typeof request==="string"?request:request.url;const cc=response.headers.get("Cache-Control")||"";const seconds=Number((cc.match(/max-age=(\d+)/)||[])[1]||60);entries.set(key,{response:response.clone(),expires:Date.now()+seconds*1000});}
}};
const server=createServer(async(req,res)=>{
 if(req.url==="/healthz"){res.writeHead(200,{"content-type":"text/plain"});res.end("ok");return;}
 try{const request=new Request("http://"+(req.headers.host||"localhost")+req.url,{method:req.method,headers:req.headers});const response=await worker.fetch(request,{BOT_TOKEN:process.env.BOT_TOKEN||""});res.writeHead(response.status,Object.fromEntries(response.headers.entries()));res.end(Buffer.from(await response.arrayBuffer()));}
 catch(error){res.writeHead(500,{"content-type":"text/plain; charset=utf-8"});res.end("Internal server error");console.error(error);}
});
server.listen(Number(process.env.PORT||3000),"0.0.0.0");
