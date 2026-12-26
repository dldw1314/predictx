import fallback from './fixtures.json'
import {createAccount,createClient,isSuccessful} from 'genlayer-js'
import {studionet} from 'genlayer-js/chains'
import {switchToStudio,assertStudioSigner} from './wallet.mjs'
import {address,football,discovery} from './network.json'
const rpc=createClient({chain:studionet})
const $=id=>document.getElementById(id),box=$('box'),body=$('body'),store='predictx-studionet-v1'
let account='',active,page='Markets',cat='Trending',markets=[],busy=false
function show(t,h){$('caption').textContent=t;body.innerHTML=h;if(!box.open)box.showModal()}
const wallets=new Map(),sessionKey=store+'-wallet'
let current,epoch=0,chooser=false,nextAction
const valid=a=>/^0x[a-f0-9]{40}$/i.test(a)
function disconnect(){
 epoch++;chooser=false;nextAction=null
 current?.removeListener?.('accountsChanged',changed)
 current?.removeListener?.('disconnect',disconnect)
 current=null;account='';localStorage.removeItem(sessionKey)
 $('wallet').textContent='Connect Wallet';box.close();draw()
}
function changed(){disconnect()}
function attach(p,id,a){
 const next=nextAction
 disconnect()
 current=p;account=a.toLowerCase()
 localStorage.setItem(sessionKey,JSON.stringify({id,account}))
 p.on?.('accountsChanged',changed);p.on?.('disconnect',disconnect)
 $('wallet').textContent=account.slice(0,6)+'…'+account.slice(-4)
 draw();if(next)next()
}
async function register(p,id,name){
 if(!p?.request||!id||!name||wallets.has(id)||[...wallets.values()].some(w=>w.p===p||w.name.toLowerCase()===name.toLowerCase()))return
 wallets.set(id,{p,name})
 if(chooser)options()
 const e=epoch
 try{
 const saved=JSON.parse(localStorage.getItem(sessionKey))
 if(saved?.id!==id||account||chooser)return
 const [a]=await p.request({method:'eth_accounts'})
 if(e===epoch&&valid(a)&&a.toLowerCase()===saved.account)attach(p,id,a)
 }catch{}
}
function choose(next){
 epoch++;active=undefined;nextAction=next;chooser=true;scan()
 window.dispatchEvent(new Event('eip6963:requestProvider'))
 options()
}
function options(){
 show('Connect Wallet','<p>Connecting is free. Writes require wallet confirmation and test network fees.</p><p id=hint></p>')
 if(!wallets.size)$('hint').textContent='No wallet detected. Enable your browser wallet for this site and reload.'
 for(const [id,{p,name}] of wallets){
 const b=document.createElement('button');b.className='outline full';b.textContent=name;body.append(b)
 b.onclick=async()=>{
 const e=++epoch;b.disabled=true;b.textContent='Waiting for wallet…'
 try{
 const [a]=await p.request({method:'eth_requestAccounts'})
 if(!valid(a))throw Error()
 if(e===epoch&&chooser&&box.open)attach(p,id,a)
 }catch{if(e===epoch&&chooser&&box.open){$('hint').textContent='Connection canceled or unavailable. Try again.';b.disabled=false;b.textContent=name}}
 }
 }
}
$('wallet').onclick=()=>{
 if(!account)return choose()
 show('Connected wallet','<p style="overflow-wrap:anywhere">'+account+'</p><p>StudioNet · Public predictions</p><button class="outline full" id=copy>Copy address</button><button class="primary full" id=off>Disconnect</button>')
 $('off').onclick=disconnect
 $('copy').onclick=async()=>{try{await navigator.clipboard.writeText(account);$('copy').textContent='Copied'}catch{$('copy').textContent='Select the address above'}}
}
box.onclose=()=>{if(!box.open){active=undefined;if(chooser){epoch++;chooser=false;nextAction=null}}}
window.addEventListener('eip6963:announceProvider',({detail:d})=>{if(typeof d?.info?.name==='string')register(d.provider,d.info.rdns,d.info.name.trim())})
window.dispatchEvent(new Event('eip6963:requestProvider'))
function scan(){for(const p of window.ethereum?.providers?.length?window.ethereum.providers:wallets.size?[]:[window.ethereum]){
 const n=p?.isRabby?'Rabby':p?.isOkxWallet?'OKX Wallet':p?.isMetaMask?'MetaMask':'Browser wallet'
 register(p,n,n)
}}
setTimeout(scan,180);window.addEventListener('ethereum#initialized',scan)
const pending='px:'+address,explorer='https://explorer-studio.genlayer.com/',time=()=>Date.now()/1000
const date=t=>new Date(t*1000).toISOString().slice(0,16).replace('T',' ')+' UTC'
function message(text,hash){
 const e=$('status');e.className='panel';e.textContent=text+' '
 if(hash){const a=document.createElement('a');a.href=explorer+'transactions/'+hash;a.target='_blank';a.textContent='Transaction ↗';e.append(a)}
}
let readVersion=0
async function loadMarkets(address){let rows=[],before='0'
 do{
 const part=JSON.parse(await rpc.readContract({address,functionName:'page',args:[before]}))
 rows.push(...part)
 if(part.length<10||Number(part.at(-1).index)<=1)break
 before=String(Number(part.at(-1).index)-1)
 }while(rows.length<100)
 return rows
}
async function refresh(){
 const revision=++readVersion
 const warning=$('readWarning')
 let crypto,sport
 try{
  ;[crypto,sport]=await Promise.all([loadMarkets(address),loadMarkets(football)])
 }catch{
  if(revision===readVersion){
   warning.hidden=false
   warning.textContent=markets.length?'Refresh failed. Showing previously loaded markets. Retry when connected.':'Unable to load StudioNet markets. Check your connection and refresh.'
  }
  return false
 }
 if(revision===readVersion){warning.hidden=true;warning.textContent=''}
 if(revision===readVersion){markets=[...sport,...crypto].sort((a,b)=>Number(!!a.winner)-Number(!!b.winner)||a.hour-b.hour);draw()}
}
async function track(hash){
 message('Waiting for final confirmation…',hash)
 const r=await rpc.waitForTransactionReceipt({hash,waitUntil:'finalized',interval:4000,retries:80})
 if(r.lifecycle?.state!=='finalized')throw Error('Transaction pending. Refresh to resume.')
 localStorage.removeItem(pending)
 if(!isSuccessful(r)||r.lifecycle.outcome!=='accepted'||(r.txExecutionResultName&&r.txExecutionResultName!=='FINISHED_WITH_RETURN'))return message('Finalized without successful execution.',hash)
 if(await refresh()===false)return message('Transaction finalized. Refresh to see the updated market.',hash)
 message('Finalized · Check the market for its updated status.',hash)
}
async function run(fn){
 if(busy)return
 busy=true
 try{await fn()}catch(e){message(e.code===4001?'Request declined.':e.shortMessage||e.message||'Please retry.',localStorage.getItem(pending))}
 finally{busy=false;draw()}
}
function confirmCall(method,args,label,destination=address){
 if(!account)return choose(()=>confirmCall(method,args,label,destination))
 const owner=account,p=current,session=epoch
 show('Confirm on StudioNet','<h2>'+label+'</h2><p>Entry fee: 0 GEN · No stake</p><p>Network fees apply in test GEN. Your address and action will be public. Picks cannot be changed.</p><button id=send class="primary full">Continue to wallet</button>')
 $('send').onclick=()=>{box.close();run(async()=>{
 if(method==='play'&&args[1]!=='SETTLE'&&markets.some(m=>m.key===args[0]&&time()>=m.hour))throw Error('Voting has closed.')
 if(localStorage.getItem(pending))return track(localStorage.getItem(pending))
 message('Checking wallet and estimating network fees…')
 await switchToStudio(p);await assertStudioSigner(p,owner)
 const client=createClient({chain:studionet,account:owner,provider:p})
 const {distribution,feeValue,messageAllocations}=await client.estimateTransactionFees()
 const call={address:destination,functionName:method,args,fees:{distribution,feeValue,messageAllocations}}
 await client.simulateWriteContract(call)
 await assertStudioSigner(p,owner)
 if(epoch!==session||p!==current)throw Error('Wallet changed. Review your selection.')
 message('Confirm in your wallet. Only the StudioNet network fee applies.')
 const h=await client.writeContract(call)
 localStorage.setItem(pending,h)
 page='Markets';cat='Trending';$('search').value=''
 await track(h)
 })}
}
$('add').onclick=function create(){
 if(!account)return choose(create)
 if(cat==='Sports')return chooseFixture()
 show('New BTC/USD market','<button type=button class="link full" id=sport>Choose Premier League football ↗</button><h2>Will Bitcoin close above…?</h2><form id=form><label>Target · whole USD<input id=target type=number min=1 max=9999999 required value=95000></label><label>Candle length<select id=step><option value=60>1 minute</option><option value=3600>1 hour</option></select></label><label>Voting closes / candle starts (UTC)<input required type=datetime-local id=start></label><p id=rule></p><button class="primary full">Review market</button></form>')
 $('sport').onclick=chooseFixture
 const step=$('step'),start=$('start')
 function update(){const t=Date.parse(start.value+'Z')/1000;$('rule').textContent=isFinite(t)?'Settlement opens '+date(t+2*Number(step.value))+'. Equal counts as No.':''}
 step.onchange=()=>{start.value=new Date(Math.ceil((time()+600)/step.value)*step.value*1000).toISOString().slice(0,16);update()}
 step.onchange();start.onchange=update
 $('form').onsubmit=e=>{
 e.preventDefault()
 const t=Date.parse(start.value+'Z')/1000,n=Number($('target').value)
 if(!Number.isInteger(n)||t%step.value||t<time()+180||t>time()+2592000){$('rule').textContent='Choose an aligned UTC start from 3 minutes to 30 days ahead.';return}
 confirmCall(step.value==='60'?'minute':'create',[String(t),String(n)],'BTC above $'+n+' · '+date(t)+' · '+step.selectedOptions[0].text)
 }
}
const safe=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
async function chooseFixture(){
 show('Premier League','<p>Home win = Yes. A draw or away win = No.</p><p id=feed>Loading schedule…</p><select id=games></select><button class="primary full" id=next disabled>Review match</button>')
 const games=$('games'),next=$('next'),feed=$('feed')
 let choices=fallback
 try{
 const c=createClient({chain:studionet,account:createAccount()})
 const data=JSON.parse(await c.simulateWriteContract({address:discovery,functionName:'football',args:[],leaderOnly:true}))
 const names=new Map(data.teams)
 choices=data.fixtures.filter(f=>f[0]&&f[5]&&!f[8]).map(f=>[...f.slice(0,6),names.get(f[3]),names.get(f[4])].map(String))
 feed.textContent='Official fixture list · UTC'
 }catch{feed.textContent='Saved schedule · Contract rechecks details before creation.'}
 for(const f of choices.filter(f=>Date.parse(f[5])/1000>time()+180&&!markets.some(m=>m.key==='LIVE-'+f[2])).sort((x,y)=>x[5].localeCompare(y[5]))){
 games.add(new Option(f[6]+' vs '+f[7]+' · '+date(Date.parse(f[5])/1000),JSON.stringify(f)))
 }
 if(!games.length){feed.textContent='No available matches. Try again later.';return}
 next.disabled=false
 next.onclick=()=>{const f=JSON.parse(games.value);confirmCall('create',[f,'LIVE'],'Home win? '+safe(f[6])+' vs '+safe(f[7])+' · '+safe(f[5]),football)}
}
const clubs={'Aston Villa':['AVL','#80244c','#94d9fc'],Leeds:['LEE','#1354a3','#ffe058'],Everton:['EVE','#1443be','#fff'],Sunderland:['SUN','#ce2038','#fff'],Fulham:['FUL','#192131','#eee'],Brighton:['BHA','#1468cd','#fff'],Spurs:['TOT','#142d5c','#b9d7ff'],Bournemouth:['BOU','#c42331','#171723'],'Hull City':['HUL','#a95505','#ffc04b'],Liverpool:['LIV','#c30e32','#80dccc'],Newcastle:['NEW','#1c2433','#eee'],'Man City':['MCI','#267bc0','#b2e4ff'],Chelsea:['CHE','#1257ba','#f3c645']}
function badge(name){
 const [code,c,b]=clubs[name]||[safe(name.slice(0,3).toUpperCase()),'#294a90','#90beff']
 return '<div class=team><span style="--club:'+c+';--trim:'+b+'">'+code+'</span>'+safe(name)+'</div>'
}
const feedURL='https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600'
let preview='Reference unavailable'
async function quote(){
 if(document.hidden)return
 try{
  const data=await (await fetch(feedURL,{cache:'no-store',signal:AbortSignal.timeout(9000)})).json()
  const rows=data.sort((a,b)=>a[0]-b[0]).slice(-25),last=rows.at(-1)[0]
  const prices=rows.map(r=>Number(r[4]))
  if(rows.length!==25||last!==Math.floor(time()/3600)*3600||rows.some((r,i)=>r[0]!==last-(24-i)*3600)||prices.some(v=>!Number.isFinite(v)||v<=0))throw Error()
  const low=Math.min(...prices),span=Math.max(...prices)-low||1
  const points=prices.map((v,i)=>i*5+','+(40-36*(v-low)/span).toFixed(2)).join(' ')
  const value=prices.at(-1),delta=(value/prices[0]-1)*100
  preview='<div><small>Coinbase · '+new Date().toISOString().slice(11,16)+' UTC</small><strong>$'+value.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})+'</strong></div><div style="color:'+(delta>=0?'#087858':'#ba2945')+'"><svg viewBox="0 0 120 44" aria-label="Hourly BTC/USD reference"><polyline fill="none" stroke="currentColor" stroke-width="2.3" stroke-linejoin="round" points="'+points+'"/></svg>'+(delta>=0?'+':'')+delta.toFixed(2)+'% · 24h</div>'
 }catch{preview='Coinbase reference unavailable'}
 document.querySelectorAll('.quote').forEach(x=>x.innerHTML=preview)
}
function polish(a,m,row,mine,n){
 const pill=a.querySelector('.pill')
 pill.dataset.state=m.winner||(time()<m.hour?'open':'pending')
 if(!n)a.querySelector('.bar').style.background='#e8edf6'
 row.classList.add('actions')
 if(mine&&!m.winner&&time()<m.hour){
  row.textContent='✓  Your pick: '+mine
  row.classList.add('picked',mine)
 }
 if(!m.fixture&&!m.winner){
  const link=document.createElement('a')
  link.className='quote';link.href=feedURL;link.target='_blank';link.rel='noopener'
  link.title='Reference only. Settlement uses the contract’s multi-exchange rules.'
  link.innerHTML=preview
  a.querySelector('.question').after(link)
 }
}
function upcoming(cat){
 const [label,desc,path]={
 Technology:['Technology','AI launches, product releases and tech milestones.','M4 4h16v16H4z M9 9h6v6H9z M8 1v3m8-3v3M8 20v3m8-3v3M1 8h3m-3 8h3M20 8h3m-3 8h3'],
 Politics:['Politics','Elections and political events around the world.','M2 9l10-6 10 6H2z M5 12v6m5-6v6m4-6v6m5-6v6M2 21h20'],
 Stocks:['Stocks','Share prices, earnings and market movements.','M3 3v18h18M6 16l5-6 4 3 6-8m-6 0h6v6']
 }[cat]
 return '<div class="wide panel soon"><svg viewBox="0 0 24 24"><path d="'+path+'"/></svg><h2>'+label+' markets</h2><p>'+desc+'</p><span class=pill>Coming soon</span></div>'
}

quote();setInterval(quote,60000)
document.addEventListener("visibilitychange",quote)
function footballCard(m){
 const f=m.fixture,home=safe(f[6]),away=safe(f[7]),q='Will '+home+' beat '+away+'?',label=m.replay?'Replay · Unranked':'Premier League'
 const picks=Object.values(m.votes),mine=m.votes[account],n=picks.length,pct=n?Math.round(100*picks.filter(x=>x==='YES').length/n):50
 const a=document.createElement('article'),open=time()<m.hour
 const state=m.winner?'Resolved · '+m.winner:open?'Open':'Pending';a.className='football'
 a.innerHTML='<div class="row between"><small>⚽ '+label+' · GW '+f[0]+'</small><span class="pill '+(open&&!m.winner?'green':'')+'">'+state+'</span></div><div class=match>'+badge(f[6])+'<b>'+(m.winner?m.score.join(' – '):'VS')+'</b>'+badge(f[7])+'</div><div class=kick>'+date(Date.parse(f[5])/1000)+'</div><div class=question>'+q+'</div><small>'+(m.replay?'Historical result · No points':'Draw or away win counts as No')+'</small><div class=bar style="--v:'+pct+'%;'+(n?'':'background:#e8edf6')+'"></div><div class="row between tally"><small>'+n+(n===1?' vote':' votes')+(mine&&(!open||m.winner)?' · You picked '+mine:'')+'</small><b>'+(n?pct+'% Yes':'No picks yet')+'</b></div><div class=row></div>'
 const row=a.lastChild
 if(m.winner)row.textContent=f[6]+' '+m.score.join(' – ')+' '+f[7]+(!m.replay&&mine===m.winner?' · +10 pts':'')
 else for(const action of open?(mine||n>=100?[]:['YES','NO']):['SETTLE']){
 const b=document.createElement('button');b.className=action==='NO'?'no':'yes';b.disabled=busy;b.textContent=action==='SETTLE'?'Check final score':action
 b.onclick=()=>confirmCall('play',[m.key,action],label+' · '+action+' · '+q+' '+safe(f[5]),football);row.append(b)
 }
 const detail=document.createElement('button');detail.className='link full';detail.textContent='Rules & official source ↗'
 detail.onclick=()=>show(label,'<h2>'+q+'</h2><p>Premier League · Matchweek '+f[0]+' · Fixture '+f[1]+'</p><p>Voting closes '+date(m.hour)+'. Only a home win counts as Yes. Anyone can request settlement after the official final score. Changed or unfinished fixtures cannot settle.</p><a target="_blank" href="https://fantasy.premierleague.com/api/fixtures/?event='+f[0]+'">Official feed ↗</a>')
 polish(a,m,row,mine,n);clock(a,m);a.append(detail);return a
}
function tabs(id,items,value,change){
 const root=$(id);root.replaceChildren()
 for(const item of items){const b=document.createElement('button');b.textContent=item;b.className=item===value?'on':'';b.onclick=()=>{change(item);$('search').value='';draw()};root.append(b)}
}
function phase(m,now){
 if(m.winner)return 2
 return now<m.hour?0:1
}
function clock(card,m){
 if(m.winner)return
 const el=document.createElement('small')
 el.className='countdown'
 el.dataset.until=m.hour
 el.dataset.ready=m.fixture?0:m.hour+2*m.step
 el.dataset.open=String(time()<m.hour)
 el.dataset.wait=String(time()<Number(el.dataset.ready))
 card.querySelector('.bar').before(el)
}
function tick(){
 const now=time()
 for(const el of document.querySelectorAll('.countdown')){
  const end=Number(el.dataset.until),ready=Number(el.dataset.ready)
  if(String(now<end)!==el.dataset.open||String(now<ready)!==el.dataset.wait){draw();return}
  const left=Math.ceil((now<end?end:ready)-now)
  const duration=[Math.floor(left/3600),Math.floor(left/60)%60,left%60].map(n=>String(n).padStart(2,'0')).join(':')
  el.classList.toggle('urgent',now<end&&left<=3600)
  el.textContent=now<end?'Voting closes in '+duration:!ready?'Awaiting official result':left>0?'Settlement opens in '+duration:'Awaiting settlement'
 }
}
setInterval(tick,1000)
document.addEventListener('visibilitychange',()=>{if(!document.hidden)tick()})
function draw(){
 tabs('nav',['Markets','My predictions','Leaderboard'],page,x=>{page=x;cat='Trending'})
 tabs('filters',page==='Markets'?['Trending','Crypto','Sports','Technology','Politics','Stocks','Pending','Resolved']:[],cat,x=>cat=x)
 $('title').textContent=page==='Markets'?'Explore markets':page
 const scores={},out=$('cards')
 for(const m of markets)if(!m.replay)for(const [a,v] of Object.entries(m.votes))scores[a]=(scores[a]||0)+(v===m.winner?10:0)
 $('points').textContent=account?(scores[account]||0)+' pts':''
 const live=markets.filter(m=>!m.winner&&m.hour>time()).length
 const walletsSeen=new Set(markets.flatMap(m=>Object.keys(m.votes))).size
 const done=markets.filter(m=>m.winner).length
 $('stats').innerHTML='<div class="metrics">'+[[live,'Open markets'],[walletsSeen,'Unique wallets'],[markets.length-live-done,'Pending'],[done,'Resolved']].map(([n,label])=>'<div><strong>'+n+'</strong>'+label+'</div>').join('')+'</div><div class="row between"><small>Latest 100 per category · '+markets.length+' loaded</small><button class=link id=reload>Refresh ↻</button></div><br>'
 $('reload').onclick=()=>run(()=>localStorage.getItem(pending)?track(localStorage.getItem(pending)):refresh())
 out.replaceChildren()
 if(page==='Leaderboard'){
 out.innerHTML='<div class="panel wide">Points from settled predictions'+Object.entries(scores).sort((a,b)=>b[1]-a[1]).map(([a,v],i)=>'<div class="rank row between">#'+(i+1)+' '+a.slice(0,6)+'…'+a.slice(-4)+'<b>'+v+' pts</b></div>').join('')+'</div>';return}
 if(page==='Markets'&&!['Trending','Crypto','Sports','Pending','Resolved'].includes(cat)){
 out.innerHTML=upcoming(cat);return}
 const now=time()
 for(const m of [...markets].sort((a,b)=>phase(a,now)-phase(b,now)||(phase(a,now)===0?a.hour-b.hour:b.hour-a.hour))){
 if(page==='Markets'&&((cat==='Trending'&&phase(m,now)!==0)||(cat==='Pending'&&phase(m,now)!==1)||(cat==='Resolved'&&!m.winner)))continue
 if(m.fixture){
 if(cat==='Crypto'||(cat==='Resolved'&&!m.winner)||(page==='My predictions'&&!m.votes[account]))continue
 if(('football premier league '+m.fixture.join(' ')).toLowerCase().includes($('search').value.toLowerCase()))out.append(footballCard(m))
 continue
 }
 if(cat==='Sports')continue
 const votes=Object.values(m.votes),mine=m.votes[account],n=votes.length,p=n?Math.round(votes.filter(x=>x==='YES').length*100/n):50
 const q='Will Bitcoin close above $'+m.dollars.toLocaleString('en-US')+'?'
 if(page==='My predictions'?!mine:cat==='Resolved'&&!m.winner)continue
 if(!('btc '+q+' '+m.dollars).toLowerCase().includes($('search').value.toLowerCase()))continue
 const a=document.createElement('article'),open=time()<m.hour,ready=time()>=m.hour+2*m.step
 const state=m.winner?'Resolved · '+m.winner:open?'Open':ready?'Ready to settle':'Voting closed'
 a.innerHTML='<div class="row between"><b><i class=coin>₿</i> BTC/USD · '+m.step/60+' min</b><span class=pill>'+state+'</span></div><div class=question>'+q+'</div><small>Voting closes '+date(m.hour)+'</small><p>Settle from '+date(m.hour+2*m.step)+'</p><div class="bar" style="--v:'+p+'%"></div><p>'+n+(n===1?' vote · ':' votes · ')+(n?p+'% Yes':'No picks yet')+(mine&&(!open||m.winner)?' · You picked '+mine:'')+'</p><div class=row></div>'
 const row=a.lastChild
 function action(x){let b=document.createElement('button');b.className=x==='NO'?'no':'yes';b.textContent=x;b.disabled=busy;b.onclick=()=>confirmCall('play',[m.key,x],x+' · '+q+' '+date(m.hour)+' · '+m.step/60+' min');row.append(b)}
 if(m.winner)row.textContent='Close $'+(m.price/100).toFixed(2)+(mine===m.winner?' · +10 pts':'')
 else if(open&&!mine&&n<100){action('YES');action('NO')}
 else if(ready)action('SETTLE')
 if(m.status&&!m.winner){
 const why=document.createElement('p');why.textContent='No verdict · '+m.status+' · Retry when prices agree.';a.append(why)
}
 const detail=document.createElement('button');detail.className='link full';detail.textContent='Rules & sources ↗'
 detail.onclick=()=>show('Market #'+m.index,'<h2>'+q+'</h2><p>UTC start: '+date(m.hour)+' · '+m.step/60+' min. Equal counts as No. Up to 100 picks.</p><p>Median of three closes within 0.5%, or midpoint of one qualifying pair. If unclear, retry settlement later.</p><b>'+(m.status||'Awaiting settlement')+'</b>'+m.sources.map((url,i)=>'<p><a target="_blank" href="'+url+'">'+['Coinbase','Bitstamp','Bitfinex'][i]+' ↗</a> '+(m.quotes?.[i]?'$'+(m.quotes[i]/100).toFixed(2):'')+'</p>').join(''))
 polish(a,m,row,mine,n);clock(a,m);a.append(detail);out.append(a)
 }
 if(page==='My predictions'&&!account){out.innerHTML='<div class=panel>Connect your wallet to see your picks.</div>';return}
 tick()
 if(!out.children.length)out.innerHTML='<div class="panel wide">No matching markets. Browse Markets or create a market.</div>'
}
$('search').oninput=draw
draw()
run(()=>localStorage.getItem(pending)?track(localStorage.getItem(pending)):refresh())
setInterval(()=>{if(!busy&&!box.open&&!document.hidden&&!localStorage.getItem(pending))refresh().catch(()=>message('Refresh failed. Displaying last loaded data.'))},20000)

