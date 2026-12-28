import makeWASocket,{useMultiFileAuthState,DisconnectReason,fetchLatestBaileysVersion} from "@whiskeysockets/baileys";
import express from "express"; import pino from "pino"; import qrcode from "qrcode-terminal";
const TOKEN=process.env.SENDER_TOKEN||""; let sock,ready=false;
async function start(){
  const {state,saveCreds}=await useMultiFileAuthState("auth"); const {version}=await fetchLatestBaileysVersion();
  sock=makeWASocket({version,auth:state,logger:pino({level:"silent"})});
  let pairAsked=false;
  sock.ev.on("creds.update",saveCreds);
  sock.ev.on("connection.update",async({connection,lastDisconnect,qr})=>{
    console.log("EVENTO CONEXAO:",connection,"qr:",!!qr,lastDisconnect?("code="+(lastDisconnect?.error?.output?.statusCode||"?")):"");
    if(qr) qrcode.generate(qr,{small:true});
    if(qr && !pairAsked && !state.creds.registered && process.env.PAIR_NUMBER){
      pairAsked=true;
      try{ const code=await sock.requestPairingCode(process.env.PAIR_NUMBER); console.log("CODIGO DE PAREAMENTO:",code); }
      catch(e){ console.log("erro pareamento:",String(e.message||e)); pairAsked=false; }
    }
    if(connection==="open"){ready=true;console.log("WhatsApp conectado");}
    if(connection==="close"){ready=false;
      const code=lastDisconnect?.error?.output?.statusCode;
      if(code!==DisconnectReason.loggedOut) setTimeout(start,5000); else console.log("Deslogado: apague data/auth e escaneie o QR");}
  });
}
start();
const app=express(); app.use(express.json());
app.use((q,s,n)=>TOKEN&&q.headers["x-token"]!==TOKEN?s.status(401).end():n());
app.get("/status",(q,s)=>s.json({ready}));
app.get("/groups",async(q,s)=>{const g=await sock.groupFetchAllParticipating();s.json(Object.values(g).map(x=>({id:x.id,name:x.subject})));});
app.post("/send",async(q,s)=>{
  try{ if(!ready) throw new Error("offline"); const {jid,text,image}=q.body;
    await (image?sock.sendMessage(jid,{image:{url:image},caption:text}):sock.sendMessage(jid,{text}));
    s.json({ok:true});}catch(e){s.status(500).json({ok:false,error:String(e.message||e)});}
});
app.listen(3000,()=>console.log("sender :3000"));
