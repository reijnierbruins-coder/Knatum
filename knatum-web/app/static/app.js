// Install the browser Buffer global before wallet/crypto dependencies are evaluated.
import "./buffer-polyfill.js";
import * as bitcoin from "bitcoinjs-lib";
import { BIP32Factory } from "bip32";
import * as ecc from "@bitcoin-js/tiny-secp256k1-asmjs";
import { Buffer } from "buffer";
import { setupWalletFeatures } from "./wallet-features.js";

globalThis.Buffer = Buffer;
bitcoin.initEccLib(ecc);
const bip32 = BIP32Factory(ecc);
const network = bitcoin.networks.bitcoin;
const $ = (id) => document.getElementById(id);
let account = null;
let scanData = null;
let signedRaw = null;
let reviewedTxid = null;
let unsignedBinary = null;

function toast(message){const el=$("toast");el.textContent=message;el.classList.add("show");setTimeout(()=>el.classList.remove("show"),3500);}
function setStatus(message){$("app-status").textContent=message;}
function satsFromXbt(value){const s=String(value).trim();if(!/^\d+(\.\d{1,8})?$/.test(s))throw new Error("Enter an XBT amount with up to 8 decimals.");const parts=s.split(".");return Number(parts[0])*100000000+Number((parts[1]||"").padEnd(8,"0"));}
function xbtFromSats(value){return (Number(value)/100000000).toFixed(8);}
function fingerprintBytes(value){if(!/^[0-9a-fA-F]{8}$/.test(value))throw new Error("Fingerprint must be 8 hexadecimal characters.");return Buffer.from(value,"hex");}
function derive(branch,index){const child=account.derive(branch).derive(index);const payment=bitcoin.payments.p2wpkh({pubkey:child.publicKey,network});return {branch,index,address:payment.address,script:payment.output,pubkey:child.publicKey,path:"m/84'/0'/0'/"+branch+"/"+index};}
async function postJson(url,body){const response=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});const data=await response.json();if(!response.ok)throw new Error(data.detail||"Request failed");return data;}
async function getNodeStatus(){
 try{
  const r=await fetch("/knatum-api/node/status",{signal:AbortSignal.timeout(10000)});
  const d=await r.json();
  if(!r.ok)throw new Error(d.detail||"Node unavailable");
  const syncing=Boolean(d.chain.initialblockdownload)||Number(d.chain.verificationprogress||0)<0.9999;
  $("node-dot").className="dot online";
  $("node-label").textContent=syncing?"Knots synchronizing":"Knots synchronized";
  return d.chain.blocks;
 }catch(e){
  $("node-dot").className="dot offline";
  $("node-label").textContent="Knots not connected";
  return 0;
 }
}
async function getDatumStatus(){
 const dot=$("datum-dot"),label=$("datum-label");
 if(!dot||!label)return null;
 try{
  const r=await fetch("/knatum-api/datum/status",{signal:AbortSignal.timeout(8000)});
  const d=await r.json();
  if(!r.ok||!d.online)throw new Error(d.error||"DATUM Gateway unavailable");
  if(d.ready){dot.className="dot online";label.textContent="DATUM ready";label.title="DATUM API is online, its saved configuration is complete and a current block template is available.";}
  else if(!d.configured){dot.className="dot pending";label.textContent="DATUM needs configuration";label.title="Missing: "+(d.missing||[]).join(", ");}
  else{dot.className="dot pending";label.textContent="DATUM waiting for node";label.title="DATUM API is online but no current block template is available yet.";}
  return d;
 }catch(e){
  dot.className="dot offline";
  label.textContent="DATUM not connected";
  label.title=e.message||"DATUM Gateway API is unavailable.";
  return null;
 }
}
function scrollWorkspaceToTop(){const reset=()=>{window.scrollTo({top:0,left:0,behavior:"instant"});document.documentElement.scrollTop=0;document.body.scrollTop=0;};reset();requestAnimationFrame(()=>requestAnimationFrame(reset));}
function activateTab(tabId){if(!tabId||!$(tabId)||!$(tabId).classList.contains("panel"))return;document.querySelectorAll(".tab").forEach(link=>{const active=link.dataset.tab===tabId;link.classList.toggle("active",active);if(active)link.setAttribute("aria-current","page");else link.removeAttribute("aria-current");});document.querySelectorAll(".panel").forEach(panel=>panel.classList.toggle("active",panel.id===tabId));}
function setupTabs(){
 history.scrollRestoration="manual";
 // Keep navigation as real same-origin anchors. Let the browser update the URL
 // and hash, then synchronize the visible panel from that URL. This avoids
 // click-handler interception desynchronizing the header shortcuts and tabs.
 const activateFromLocation=()=>{
  const id=location.hash.slice(1);
  activateTab(id&&$(id)?.classList.contains("panel")?id:"watch");
  scrollWorkspaceToTop();
 };
 window.addEventListener("hashchange",activateFromLocation);
 window.addEventListener("popstate",activateFromLocation);
 window.addEventListener("pageshow",scrollWorkspaceToTop);
 const datumFrame=document.querySelector("#datum iframe");
 if(datumFrame){const resetDatumFrame=()=>{try{const frameWindow=datumFrame.contentWindow;frameWindow.history.scrollRestoration="manual";frameWindow.scrollTo(0,0);}catch{}};datumFrame.addEventListener("load",resetDatumFrame);if(datumFrame.contentDocument?.readyState==="complete")resetDatumFrame();}
 activateFromLocation();
}
function discoverBranch(branch,usedSet){
 const addresses=[];let gap=0,lastUsed=-1,index=0;
 while(index<5000&&gap<75){
  const item=derive(branch,index);
  if(usedSet.has(item.address)){addresses.push({...item,used:true});lastUsed=index;gap=0;}
  else gap++;
  index++;
 }
 if(index>=5000&&gap<75)throw new Error("Wallet address use exceeds the Android 5,000-address descriptor range.");
 return {addresses,lastUsed,nextIndex:lastUsed+1,scannedThrough:index-1};
}
function renderWallet(result){
 const usedSet=new Set((result.used_addresses||[]).map(x=>x.address));
 const branches={0:discoverBranch(0,usedSet),1:discoverBranch(1,usedSet)};
 const addressMap=new Map();
 for(const branch of [0,1])for(const a of branches[branch].addresses)addressMap.set(a.address,a);
 const utxos=(result.utxos||[]).map(item=>{
  const a=addressMap.get(item.address);if(!a)return null;
  const conf=Number(item.confirmations)||0;
  const required=Number(item.required_confirmations)||0;
  return {...item,branch:a.branch,index:a.index,value:Number(item.value_sats),script:Buffer.from(item.script_pub_key||"","hex"),pubkey:a.pubkey,mature:!item.immature&&(required===0||conf>=required)};
 }).filter(Boolean);
 scanData={branches,transactions:result.transactions||[],utxos,tip:result.height,fp: $("fingerprint").value.trim().toLowerCase(),walletName:result.wallet_name,pruneHeight:result.prune_height};
 const balances=result.balances||{};
 $("balance").textContent=String(balances.confirmed||"0.00000000")+" XBT";
 $("pending-balance").textContent=String(balances.pending||"0.00000000")+" XBT";
 $("immature-balance").textContent=String(balances.immature||"0.00000000")+" XBT";
 $("utxo-count").textContent=String(utxos.length);
 $("history-count").textContent=String(scanData.transactions.length);
 const list=$("addresses");list.innerHTML="";list.classList.toggle("empty",!usedSet.size);
 const received=new Map((result.used_addresses||[]).map(x=>[x.address,x]));
 const used=[...branches[0].addresses,...branches[1].addresses].sort((a,b)=>a.branch-b.branch||a.index-b.index);
 const next=derive(0,branches[0].nextIndex);
 const addressRows=[...used.map(a=>({...a,meta:received.get(a.address)})),{...next,next:true}];
 addressRows.forEach(a=>{
  const row=document.createElement("div");row.className="address-row";
  const left=document.createElement("div"),small=document.createElement("small"),code=document.createElement("code");
  small.textContent=(a.branch===0?"Receive":"Change")+" · index "+a.index+(a.next?" · next":"");
  const meta=a.meta?document.createElement("small"):null;
  if(meta)meta.textContent=String(a.meta.amount||"0")+" XBT · "+Number(a.meta.confirmations||0)+" confirmations";
  code.textContent=a.address;left.append(small,code);if(meta)left.append(meta);
  const copy=document.createElement("button");copy.className="secondary";copy.textContent="Copy";
  copy.addEventListener("click",()=>navigator.clipboard.writeText(a.address).then(()=>toast("Address copied")));
  const qr=document.createElement("button");qr.className="secondary";qr.textContent="QR";
  qr.addEventListener("click",()=>window.KnatumQr?.showStaticQr(a.address,"Wallet address QR"));
  row.append(left,copy,qr);list.append(row);
 });
 const historyBox=$("history");historyBox.innerHTML="";historyBox.classList.toggle("empty",scanData.transactions.length===0);
 const ordered=[...scanData.transactions].sort((a,b)=>Number(b.blocktime||b.time||b.timereceived||0)-Number(a.blocktime||a.time||a.timereceived||0));
 ordered.forEach(t=>{
  const row=document.createElement("div");row.className="address-row";
  const left=document.createElement("div"),headline=document.createElement("strong"),detail=document.createElement("small"),address=document.createElement("code");
  const category=String(t.category||"transaction").toUpperCase();
  let amount=Number(t.amount||0);if(String(t.category).toLowerCase()==="send"&&!t.amount_includes_fee)amount+=Number(t.fee||0);
  headline.textContent=category+" · "+amount.toFixed(8)+" XBT";
  const epoch=Number(t.blocktime||t.time||t.timereceived||0);
  detail.textContent=(epoch?new Date(epoch*1000).toLocaleString():"Time unavailable")+" · "+Number(t.confirmations||0)+" confirmations"+(t.blockheight?" · #"+t.blockheight:"");
  address.textContent=t.address||"Address unavailable";left.append(headline,detail,address);
  const copyAddress=document.createElement("button");copyAddress.className="secondary";copyAddress.textContent="ADDR";
  copyAddress.disabled=!t.address;copyAddress.addEventListener("click",()=>navigator.clipboard.writeText(t.address).then(()=>toast("Address copied")));
  const txid=document.createElement("button");txid.className="secondary";txid.textContent="TXID";
  txid.addEventListener("click",()=>{navigator.clipboard.writeText(t.txid||"").then(()=>toast("TXID copied"));});
  row.append(left,copyAddress,txid);historyBox.append(row);
 });
 const ul=$("utxos");ul.innerHTML="";ul.classList.toggle("empty",utxos.length===0);
 if(!utxos.length)ul.textContent="No unspent outputs found.";
 const orderedUtxos=[...utxos].sort((a,b)=>Number(b.blockheight||0)-Number(a.blockheight||0));
 orderedUtxos.forEach((u,i)=>{
  const row=document.createElement("label");row.className="utxo-row";
  const left=document.createElement("span"),cb=document.createElement("input"),info=document.createElement("span"),amount=document.createElement("strong"),meta=document.createElement("small");
  cb.type="checkbox";cb.className="utxo-select";cb.checked=false;cb.disabled=!(u.spendable||u.solvable)||!u.mature||Number(u.confirmations)<=0;cb.dataset.index=String(utxos.indexOf(u));
  amount.textContent=xbtFromSats(u.value)+" XBT";
  meta.textContent=(u.blockheight?"#"+u.blockheight:"Unconfirmed")+" · "+(u.time?new Date(Number(u.time)*1000).toLocaleString():"Time unavailable")+" · "+u.txid.slice(0,16)+"…:"+u.vout+" · "+u.confirmations+" confirmations"+(u.immature?" · IMMATURE":"")+(u.spendable?" · spendable":" · watch-only");
  info.append(amount,meta);left.append(cb,info);row.append(left);ul.append(row);
 });
 $("create-psbt").disabled=!utxos.some(u=>(u.spendable||u.solvable)&&u.mature&&Number(u.confirmations)>0);
 const note=result.prune_height>0?" Pruned node: history before block "+result.prune_height+" may be unavailable.":"";
 $("scan-status").textContent="Android-compatible descriptor wallet scan complete. 75-address gap limit; receive/change descriptors 0–5000."+note;
 setStatus("Knots descriptor wallet scan complete.");
}
async function scanWallet(){
 try{
  const xpub=$("xpub").value.trim(),fp=$("fingerprint").value.trim().toLowerCase();
  if(!xpub||!fp)throw new Error("Enter the account xpub and master fingerprint.");
  fingerprintBytes(fp);account=bip32.fromBase58(xpub,network);
  if(!account.isNeutered())throw new Error("Import a public account xpub, never an xprv.");
  if(account.depth!==3||account.index!==0x80000000)throw new Error("Expected a BIP84 account xpub at m/84'/0'/0'.");
  $("scan-wallet").disabled=true;$("scan-status").textContent="Connecting to Knots and importing the Android-compatible watch-only descriptors…";
  const tip=await getNodeStatus();if(!tip)throw new Error("Knettermans Knots RPC is unavailable.");
  const result=await postJson("/knatum-api/wallet/scan",{account_xpub:xpub,fingerprint:fp,range_end:5000});
  renderWallet(result);
  toast("Watch-only wallet scanned using the Android descriptor-wallet method.");
 }catch(e){$("scan-status").textContent=e.message;toast(e.message);}
 finally{$("scan-wallet").disabled=false;}
}
function createPsbt(){try{if(!scanData||!account)throw new Error("Scan a wallet first.");const recipient=$("recipient").value.trim(),amount=satsFromXbt($("amount").value),feeRate=Number($("fee-rate").value);if(!recipient||amount<=0||!Number.isFinite(feeRate)||feeRate<=0||feeRate>1000000)throw new Error("Enter a valid recipient, amount and fee rate.");const dest=bitcoin.address.toOutputScript(recipient,network);const chosen=[...document.querySelectorAll(".utxo-select:checked")].map(cb=>scanData.utxos[Number(cb.dataset.index)]);const candidates=(chosen.length?chosen.filter(u=>u.confirmations>0&&u.mature):scanData.utxos.filter(u=>u.confirmations>0&&u.mature)).sort((a,b)=>b.value-a.value);if(chosen.length&&candidates.length!==chosen.length)throw new Error("Unconfirmed or immature coinbase outputs cannot be spent.");if(!candidates.length)throw new Error("No confirmed, mature UTXOs are selected.");const selected=[];let total=0,fee=0;for(const u of candidates){selected.push(u);total+=u.value;fee=Math.ceil((10+68*selected.length+31*2)*feeRate);if(total>=amount+fee)break;}if(total<amount+fee)throw new Error("Insufficient selected funds for amount and estimated fee.");let change=total-amount-fee;if(change<546){fee+=change;change=0;}const changeIndex=scanData.branches[1].lastUsed+1;const changeAddress=derive(1,changeIndex);const psbt=new bitcoin.Psbt({network});const fp=fingerprintBytes(scanData.fp);for(const u of selected){const child=account.derive(u.branch).derive(u.index);const pay=bitcoin.payments.p2wpkh({pubkey:child.publicKey,network});if(!pay.output.equals(u.script))throw new Error("UTXO script does not match the imported account xpub.");psbt.addInput({hash:u.txid,index:u.vout,sequence:0xfffffffd,witnessUtxo:{script:u.script,value:u.value},bip32Derivation:[{masterFingerprint:fp,pubkey:child.publicKey,path:"m/84'/0'/0'/"+u.branch+"/"+u.index}],sighashType:0x21});}psbt.addOutput({script:dest,value:amount});if(change>0){const child=account.derive(1).derive(changeIndex);psbt.addOutput({script:changeAddress.script,value:change,bip32Derivation:[{masterFingerprint:fp,pubkey:child.publicKey,path:changeAddress.path}]});}
const b64=psbt.toBase64();unsignedBinary=psbt.toBuffer();$("unsigned-psbt").value=b64;$("download-unsigned").disabled=false;$("show-unsigned-qr").disabled=false;$("unsigned-preview").textContent=JSON.stringify({input_count:selected.length,recipient,amount_sats:amount,amount_xbt:xbtFromSats(amount),fee_sats:fee,fee_rate_sat_vb:feeRate,change_sats:change,change_address:change?changeAddress.address:null,sighash:"Unified SIGHASH_ALL (0x21)",selected:selected.map(u=>({txid:u.txid,vout:u.vout,value_sats:u.value}))},null,2);toast("Unsigned PSBT created. Transfer it to the Android Offline Signer.");}catch(e){toast(e.message);}}
function downloadText(text,name){const url=URL.createObjectURL(new Blob([text],{type:"text/plain"}));const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}function downloadBytes(bytes,name,type){const url=URL.createObjectURL(new Blob([bytes],{type}));const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
async function loadSignedFile(file){const bytes=new Uint8Array(await file.arrayBuffer());const isBinary=bytes.length>=5&&bytes[0]===0x70&&bytes[1]===0x73&&bytes[2]===0x62&&bytes[3]===0x74&&bytes[4]===0xff;if(isBinary){$("signed-psbt").value=Buffer.from(bytes).toString("base64");return;}const text=new TextDecoder().decode(bytes).trim().replace(/\s+/g,"");if(!text.startsWith("cHNidP"))throw new Error("File is neither a binary PSBT nor a Base64 PSBT text file.");$("signed-psbt").value=text;}
function previewSignedPsbt(psbt){if(!account||!scanData)throw new Error("Import the watch-only xpub and fingerprint before reviewing a signed PSBT.");const inputs=psbt.data.inputs,outputsRaw=psbt.txOutputs,fp=fingerprintBytes(scanData.fp);let totalIn=0;for(let i=0;i<inputs.length;i++){const inp=inputs[i];if(inp.sighashType!==0x21)throw new Error("Input "+i+" does not use unified SIGHASH_ALL (0x21).");if(!inp.witnessUtxo||!inp.partialSig||inp.partialSig.length!==1)throw new Error("Input "+i+" is not a supported signed native-SegWit input.");if(!inp.partialSig[0].signature.length||inp.partialSig[0].signature[inp.partialSig[0].signature.length-1]!==0x21)throw new Error("Input "+i+" signature does not end in 0x21.");const derivs=(inp.bip32Derivation||[]).filter(d=>d.masterFingerprint.equals(fp));if(derivs.length!==1)throw new Error("Input "+i+" does not match the imported master fingerprint.");const match=derivs[0],m=match.path.match(/^m\/84'\/0'\/0'\/(0|1)\/(\d+)$/);if(!m)throw new Error("Input "+i+" has an unexpected BIP84 derivation path.");const child=account.derive(Number(m[1])).derive(Number(m[2]));if(!child.publicKey.equals(match.pubkey))throw new Error("Input "+i+" public key does not match the imported xpub.");const payment=bitcoin.payments.p2wpkh({pubkey:child.publicKey,network});if(!payment.output.equals(inp.witnessUtxo.script))throw new Error("Input "+i+" spent script does not match the imported wallet.");totalIn+=Number(inp.witnessUtxo.value);}const outputs=outputsRaw.map((o,i)=>{let address="(non-standard script)";try{address=bitcoin.address.fromOutputScript(o.script,network);}catch{}let isChange=false;const derivs=(psbt.data.outputs[i].bip32Derivation||[]).filter(d=>d.masterFingerprint.equals(fp));if(derivs.length){if(derivs.length!==1)throw new Error("Output "+i+" has ambiguous change derivation metadata.");const d=derivs[0],m=d.path.match(/^m\/84'\/0'\/0'\/1\/(\d+)$/);if(!m)throw new Error("Output "+i+" has an unexpected change derivation path.");const child=account.derive(1).derive(Number(m[1]));if(!child.publicKey.equals(d.pubkey))throw new Error("Output "+i+" change public key does not match the imported xpub.");const payment=bitcoin.payments.p2wpkh({pubkey:child.publicKey,network});if(!payment.output.equals(o.script))throw new Error("Output "+i+" change script does not match the imported wallet.");isChange=true;}return {index:i,address,value_sats:Number(o.value),value_xbt:xbtFromSats(Number(o.value)),change:isChange};});const totalOut=outputs.reduce((s,o)=>s+o.value_sats,0);if(totalOut>totalIn)throw new Error("Outputs exceed the verified input total.");return {inputs:inputs.length,outputs,fee_sats:totalIn-totalOut,fee_xbt:xbtFromSats(totalIn-totalOut),policy:"Wallet-bound BIP84 inputs; unified SIGHASH_ALL (0x21) required"};}
async function finalizeSigned(){try{const b64=$("signed-psbt").value.replace(/\s+/g,"");if(!b64)throw new Error("Import the signed PSBT from the Android Offline Signer.");const psbt=bitcoin.Psbt.fromBase64(b64,{network});const preview=previewSignedPsbt(psbt);$("finalize-preview").textContent="Imported PSBT structure:\n"+JSON.stringify(preview,null,2)+"\n\nAsking Knots to verify signatures and finalize…";const result=await postJson("/knatum-api/node/finalize",{psbt:b64});if(!result.allowed)throw new Error("Knots rejected this transaction: "+(result.reject_reason||"not accepted"));signedRaw=result.raw_tx_hex;reviewedTxid=result.txid;$("finalize-preview").textContent=JSON.stringify({txid:result.txid,vsize:result.vsize,fee_btc:result.fee_btc,allowed:result.allowed,outputs:preview.outputs},null,2);$("broadcast-box").classList.remove("hidden");$("broadcast").disabled=false;toast("Knots finalized and accepted the transaction for mempool.");}catch(e){signedRaw=null;reviewedTxid=null;$("broadcast-box").classList.add("hidden");$("finalize-preview").textContent="Validation failed: "+e.message;}}
async function broadcast(){try{if(!signedRaw||!reviewedTxid)throw new Error("No validated transaction is ready.");if(!window.confirm("Broadcast "+reviewedTxid+" to the Knots network? Check the recipient, amount and fee first."))return;const result=await postJson("/knatum-api/node/broadcast",{raw_tx_hex:signedRaw,txid:reviewedTxid,confirmed:true});toast("Broadcast accepted: "+result.txid);$("broadcast").disabled=true;}catch(e){toast(e.message);}}
function clearWallet(){account=null;scanData=null;signedRaw=null;reviewedTxid=null;unsignedBinary=null;$("history").innerHTML="";$("history").classList.add("empty");["xpub","fingerprint","recipient","amount","signed-psbt","unsigned-psbt"].forEach(id=>$(id).value="");$("wallet-summary").classList.add("hidden");$("addresses").textContent="Scan an account to display its used addresses and next receive address.";$("addresses").classList.add("empty");$("utxos").textContent="No wallet scan yet.";$("utxos").classList.add("empty");$("create-psbt").disabled=true;$("download-unsigned").disabled=true;$("show-unsigned-qr").disabled=true;$("broadcast-box").classList.add("hidden");$("scan-status").textContent="Wallet cleared.";}
function setup(){setupTabs();setupWalletFeatures({bitcoin,bip32,network,toast,getUnsignedPsbt:()=>unsignedBinary,setSignedPsbt:value=>{$("signed-psbt").value=value;}});$("scan-wallet").addEventListener("click",scanWallet);$("clear-wallet").addEventListener("click",clearWallet);$("create-psbt").addEventListener("click",createPsbt);$("download-unsigned").addEventListener("click",()=>{if(unsignedBinary)downloadBytes(unsignedBinary,"knatum-unsigned.psbt","application/octet-stream");});$("signed-file").addEventListener("change",e=>{if(e.target.files[0])loadSignedFile(e.target.files[0]).catch(err=>toast(err.message));});$("finalize-psbt").addEventListener("click",finalizeSigned);$("broadcast").addEventListener("click",broadcast);getNodeStatus();getDatumStatus();setInterval(()=>{getNodeStatus();getDatumStatus();},15000);window.addEventListener("focus",getDatumStatus);}
document.addEventListener("DOMContentLoaded",setup);
