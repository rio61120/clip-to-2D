globalThis.MeoQue=((base,hood)=>{

const ink='#17161d',white='#ffffff',pink='#ff9191',gold='#ffb512',shade='#e3e1eb',pi=Math.PI,{sin,cos}=Math
const names={
 face:{neutral:'Bình thản',happy:'Vui vẻ',curious:'Tò mò',think:'Suy nghĩ',wow:'Ngạc nhiên',panic:'Hoảng hốt',sad:'Buồn',angry:'Tức giận',sleepy:'Buồn ngủ',smug:'Đắc ý',laugh:'Cười lớn',wink:'Nháy mắt',love:'Mê mẩn',cry:'Khóc',worry:'Lo lắng',doubt:'Nghi ngờ',focus:'Tập trung',shy:'Ngại ngùng',sleep:'Ngủ say',idea:'Sáng kiến'},
 pose:{stand:'Đứng',wave:'Chào',point:'Chỉ hướng',explain:'Giải thích',think:'Chống cằm',shrug:'Nhún vai',cheer:'Ăn mừng',hip:'Chống hông',shock:'Giật mình',reach:'Đưa tay',read:'Đọc sách',phone:'Xem điện thoại',walk:'Bước đi',run:'Chạy',jump:'Bật nhảy',sit:'Ngồi ghế',sleep:'Nằm ngủ',listen:'Lắng nghe',thumb:'Đồng ý'},
 view:{front:'Chính diện',left3:'Ba phần tư trái',right3:'Ba phần tư phải',left:'Nghiêng trái',right:'Nghiêng phải',back:'Sau lưng'},
 outfit:{base:'Nguyên bản',hoodie:'Hoodie vàng',tee:'Áo sọc',lab:'Áo phòng thí nghiệm',pajama:'Đồ ngủ',scarf:'Khăn quàng'},
 mouth:{auto:'Theo nét mặt',rest:'Nghỉ',closed:'M B P',a:'A',e:'E',i:'I',o:'O',u:'U',fv:'F V',l:'L'},
 motion:{still:'Đứng yên',idle:'Thở nhẹ',wave:'Vẫy tay',nod:'Gật đầu',look:'Nhìn quanh',point:'Chỉ lên',think:'Nghĩ ra',shrug:'Nhún vai',jump:'Nhảy và tiếp đất',land:'Nhảy xuống và tiếp đất',sitDown:'Hạ người xuống ghế',walk:'Đi bộ',run:'Chạy',sleep:'Ngủ',startle:'Giật mình',read:'Đọc sách'}}
const span={still:1,idle:3,wave:2,nod:1.6,look:3,point:2,think:3,shrug:2,jump:1.8,land:1.2,sitDown:1.25,walk:1.2,run:.9,sleep:4,startle:2,read:3}
const path=(d,f='none',w=8,s=ink)=>`<path d="${d}" fill="${f}" stroke="${s}" stroke-width="${w}"/>`
const el=(x,y,w,h,c=ink,k=0)=>`<ellipse cx="${x}" cy="${y}" rx="${w}" ry="${h}" fill="${c}" stroke="${ink}" stroke-width="${k}"/>`
const group=(id,item,tr='')=>`<g id="${id}" transform="${tr||'translate(0 0)'}">${item}</g>`
const at=(x,y,r=0,s=1,sy=s)=>`translate(${x} ${y}) rotate(${r}) scale(${s} ${sy})`
const piece=(s,a,b)=>s.slice(s.indexOf(a),s.indexOf(b,s.indexOf(a)+1))
const head=piece(base,'<g id="head"','<g id="neutral-eyes"'),faceShape=piece(head,'<path id="face"','<path id="forelock"'),hair=piece(head,'<path id="forelock"','<g id="whiskers"'),whisk=head.slice(head.indexOf('<g id="whiskers"')),body=piece(base,'<g id="torso"','<g id="outfit"')
const eyes=piece(base,'<g id="neutral-eyes"','<path id="mouth"')
const coat=piece(hood,'<g id="outfit">','<g id="head"')
const wrap=s=>base.split('<title>')[0]+'<title>Mèo Que • V04</title>'+s+'</svg>'
const grin=path('M260 317Q307 325 352 314C352 392 269 398 260 317Z','#792e3d')+path('M278 352Q306 329 334 350Q309 386 278 352',pink,0)
const smile=path('M277 327Q305 354 333 325'),frown=path('M277 349Q305 317 334 348')
const mouths={rest:path('M294 331L320 330','none',7),closed:path('M280 330Q304 335 332 329'),a:el(306,342,29,34,'#762d41',7)+el(306,358,17,9,pink),e:path('M265 325Q304 334 347 324Q343 362 306 359Q270 360 265 325Z','#802f45',7)+path('M275 331L338 331L336 339H278Z',white,0),i:path('M268 322Q302 331 345 322Q313 359 268 322Z',white,6),o:el(305,339,19,25,'#692839',7),u:el(305,337,10,13,'#712e40',7),fv:path('M279 327H333Q332 351 302 346Q279 344 279 327Z',white,7)+path('M289 342L321 341','none',5),l:el(305,340,24,23,'#722d40',7)+el(306,345,14,13,pink)}
function flameEye(x,y,scale=1,phase=0){
 const flicker=3*sin(4*pi*phase+x)
 const outer=path(`M-17 11C-23 0 -14 -13 -10 -18Q-7 -9 -4 -11Q-8 -24 3 ${-37+flicker}Q0 -21 10 -16Q15 -11 14 -5Q20 -10 21 -16C30 11 15 23 2 25Q-12 24 -17 11Z`,'#df2137',4,'#8d192c')
 const inner=path('M-8 12Q-12 5 -4 -3Q-2 3 1 2Q2 -5 7 -10Q6 -1 12 5Q18 18 5 20Q-4 21 -8 12Z','#ff7043',0)
 return group('eye-flame-'+x,outer+inner+path('M1 15Q-1 10 6 6Q12 12 7 17Z','#ffe09a',0),at(x,y,0,scale))
}
function expression(f,m,blink,dx,dy,phase){
 let e='',b='',mth=mouths.rest,acc=''
 const pair=(d,w=9)=>path(d,'none',w)+`<g transform="translate(611 -5) scale(-1 1)">${path(d,'none',w)}</g>`
 const closed=pair('M211 275Q240 302 271 274'),arc=pair('M212 286Q238 244 271 284',11)
 const dot=(x,y,sz=1)=>el(x,y,19*sz,31*sz)+el(x-6*sz,y-11*sz,6*sz,8*sz,white)
 const browUp=pair('M210 235Q237 211 267 228',8),worried=pair('M208 240Q245 238 260 216',9)
 const flush=el(208,325,24,10,'#ffb7b0')+el(402,319,24,10,'#ffb7b0')
 const pupil=(x,y,z=1)=>dot(x+dx,y+dy,z)
 const droop=pair('M212 269L268 274Q235 320 212 269Z',7)
 e=pupil(242,280)+pupil(369,275)
 switch(f){
 case 'happy': e=arc;mth=grin;break
 case 'curious':e=pupil(242,282,.87)+pupil(369,271,1.14);b=path('M340 220Q367 197 398 213');mth=mouths.u;break
 case 'think':b=path('M206 226Q253 225 263 210M341 239Q379 244 398 229');e=pupil(253,271,.93)+pupil(380,266,.93);mth=path('M299 339Q315 327 337 335');break
 case 'wow':b=browUp;e=pupil(242,280,1.13)+pupil(369,275,1.13);mth=mouths.o;break
 case 'panic':b=worried;e=el(239,281,34,38,white,7)+el(371,276,34,38,white,7)+el(240,282,9,14)+el(370,277,9,14);mth=path('M267 367C265 317 334 299 344 364Q306 349 267 367Z','#843044');acc=path('M424 219Q391 265 427 266Q454 262 424 219Z','#86d7ff',5);break
 case 'sad':b=worried;mth=frown;e=pupil(244,290,.89)+pupil(366,285,.89);break
 case 'angry':b=pair('M209 224L266 247',11);e=flameEye(242,277,1.1,phase)+flameEye(369,272,1.1,phase);mth=frown;break
 case 'sleepy':e=droop+el(239,279,13,10)+el(369,274,13,10);b=pair('M213 246L263 246',6);mth=mouths.u;break
 case 'smug':e=droop+el(239,279,13,10)+el(369,274,13,10);b=path('M340 231Q367 211 397 227');mth=path('M283 337Q329 351 348 314');break
 case 'laugh':e=pair('M211 256L264 279L213 293',11);mth=grin;acc=flush;break
 case 'wink':e=path('M211 254L263 276L214 292','none',11)+pupil(369,275);mth=smile;break
 case 'love':e=[242,369].map(x=>`<g transform="${at(x,275)}">${path('M0 32C-71 -9 -25 -49 0 -20C24 -49 72 -9 0 32Z','#ff5868',6)}</g>`).join('');mth=smile;acc=flush;break
 case 'cry':b=worried;e=closed;acc=path('M222 289Q214 320 222 357Q235 370 242 354L245 295M366 291L368 352Q386 368 389 346L386 286','#81d3ff',0);mth=frown;break
 case 'worry':b=worried;mth=path('M278 342Q289 325 301 339T329 337');break
 case 'doubt':b=path('M208 226Q234 213 264 226M344 250L395 232');mth=path('M285 339L326 328');break
 case 'focus':b=pair('M212 233Q235 249 266 247');e=pupil(242,279,.78)+pupil(369,274,.78);break
 case 'shy':acc=flush;e=pupil(232,290,.84)+pupil(359,285,.84);mth=path('M289 337Q303 350 324 334');break
 case 'sleep':e=closed;mth=mouths.u;break
 case 'idea':b=browUp;mth=smile;acc=flush;break
 }
 if(blink&&f!=='angry')e=closed
 return group('eyes',e)+group('brows',b)+group('cheeks',acc)+group('mouth',mouths[m]||mth)
}
function sideFeatures(f,m,blink,dx,dy,turn,phase){
 const ex=367-47*turn,ey=274
 const closed=blink||['sleep','laugh','cry','wink'].includes(f)
 const smileEye=f==='happy'
 const drowsy=['sleepy','smug'].includes(f)
 const wide=['panic','wow'].includes(f)
 const gazeX=Math.max(-10,Math.min(10,dx)),gazeY=Math.max(-12,Math.min(12,dy))
 const eye=f==='angry'?flameEye(0,0,1.03,phase):closed||smileEye
  ?path(smileEye&&!blink?'M-22 6Q0 -20 21 5':'M-22 -4Q0 13 21 -4','none',7)
  :drowsy?path('M-18 -5Q0 2 18 -5Q11 23 0 24Q-13 22 -18 -5Z',ink,4)
   :el(gazeX,gazeY,wide?21:15,wide?33:27)+el(gazeX-4,gazeY-10,5,7,white)
 const brow=['panic','worry','sad','cry'].includes(f)?path('M-21 0Q-1 -1 14 -13','none',6)
  :f==='angry'||f==='focus'?path('M-22 -10L18 1','none',6)
   :['wow','curious','doubt','think','idea'].includes(f)?path('M-22 0Q-1 -17 19 -6','none',6):''
 const mouth=m!=='auto'?mouths[m]:wide?mouths.o:
  ['happy','laugh','idea','shy'].includes(f)?(f==='laugh'?grin:smile):['sad','angry','cry'].includes(f)?frown:
  ['sleep','sleepy'].includes(f)?mouths.u:mouths.rest
 const eyes=group('eye-near',eye+brow.replace('<path','<path transform="translate(0 -42)"'),at(ex,ey))
 const far=turn>0?group('eye-far',f==='angry'?flameEye(1,0,.92,phase):eye,at(422+18*(1-turn),267,0,.5*turn,.86)):''
 return group('eyes',far+eyes)+group('mouth',mouth,`translate(${415-40*turn} 335) scale(.7 .76) translate(-305 -332)`)
}
const originalEars=/<g id="ears">[\s\S]*?<\/g>/
function earPair(view){
 const separation=view.endsWith('3')?103:111
 const center=300
 const exterior=path('M-51 34C-67 6 -78 -40 -65 -57C-54 -72 -16 -57 42 -13L62 9Z',white)
 const interior=path('M-46 22C-56 0 -63 -33 -56 -44Q-48 -54 26 -12Z','#ffa29c',0)
 const art=exterior+(view==='back'?'':interior)
 return group('ears',
  group('ear-near',art,at(center-separation,198))+
  group('ear-far',art,at(center+separation,198,0,-1,1)))
}
function portrait(v,f,m,blink,dx,dy,tilt,turn=0,phase=0,{nightcap=false,bubble=''}={}){
 const flip=['left','left3'].includes(v),side=['left','right'].includes(v),quarter=v.endsWith('3')
 let h=head.slice(head.indexOf('>')+1).replace(originalEars,()=>earPair(v))
 if(v==='back')h=h.split('<g id="whiskers"')[0].replace(/<path fill="#ffa[^\n]+/g,'')
 else if(side){
  const cheek=465-4*turn,forehead=431+11*turn,back=126-18*turn
  const farEar=group('ear-far',
   path('M239 181C242 146 249 111 266 82Q271 75 278 81C303 101 320 137 325 184Z',shade)+
   path('M249 161Q257 112 271 91Q275 87 278 94Q265 126 262 162Z','#f4f2f8',0),
   `translate(${34*turn} ${9*turn})`)
  const nearEar=group('ear-near',
   path('M230 217C199 205 181 179 155 123Q154 118 160 118C201 118 244 134 269 159Q280 171 274 187Q262 206 230 217Z',white)+
   path('M228 208C206 197 187 174 169 134C203 136 238 148 257 168Q265 177 259 188Q249 200 228 208Z','#ffa29c',0)+
   path('M173 130Q216 131 251 155Q261 162 266 172Q241 152 173 133Z','#fff2f3',0),
   `translate(${-18*turn} ${-6*turn})`)
  // The skull occludes the far ear. The near ear attaches on the visible temple.
  h=farEar
   +path(`M${back} 308C${back} 225 203 159 304 156C${forehead} 153 ${cheek} 216 ${cheek} 295C${cheek+12} 383 408 444 305 450C197 458 ${back} 413 ${back} 308Z`,white)
   +path(`M${back+8} 295Q${back+9} 396 257 423Q382 449 ${cheek-14} 357Q421 435 308 445C194 451 ${back+6} 390 ${back+8} 295Z`,shade,0)
   +nearEar
   +group('tuft',hair,`translate(${65-21*turn} 11)`)
   +path(`M${359-41*turn} 321Q316 314 286 319M${362-41*turn} 343Q321 343 293 356`,'none',6)
 }
 else if(quarter)h=h.replace(whisk,path('M113 318Q148 305 191 309M130 357L193 338M474 294L521 285M477 324L523 335','none',7)).replace(hair,group('tuft',hair,'translate(13 0)'))
 if(v!=='back')h+=group('features',side?sideFeatures(f,m,blink,dx,dy,turn,phase):expression(f,m,blink,dx,dy,phase),quarter?'translate(136 21) scale(.78 .93)':'')
 if(nightcap){
  const cap=side
   ?path('M220 191Q214 144 190 154Q177 160 177 190L152 189Q144 157 165 125Q193 79 255 93Q337 76 376 169Q318 155 257 195Z','#7786df')+
     path('M156 178Q163 130 194 130Q216 130 226 169Q210 145 190 154Q177 160 176 189L153 187Z','#6575c4',0)+
     path('M219 190Q291 141 375 169L376 189Q301 176 227 210Z','#b9c4fb',7)+el(164,198,15,13,'#ffe898',6)
   :path('M215 180Q234 125 285 118Q327 113 365 152L378 173Q291 155 215 196Z','#7786df')+
     path('M275 119Q231 98 196 122Q180 135 176 169L193 177Q216 140 246 145Z','#6575c4',7)+
     path('M214 177Q290 147 375 169L381 188Q294 173 219 199Z','#b9c4fb',7)+el(181,177,14,13,'#ffe898',6)
  h+=group('sleep-cap',cap)
 }
 return group('head',h+bubble,`rotate(${tilt} 300 403) ${flip?'translate(600 0) scale(-1 1)':''}`)
}


// The director supplies the physical situation, separately from narration.
const settings={
 everyday:['Đời thường','base'],stargazing:['Ngắm sao trong phòng','base'],
 cabin:['Trong khoang tàu','base'],spacewalk:['Ngoài không gian','astronaut'],
 moon:['Trên Mặt Trăng','astronaut'],diving:['Lặn dưới biển','diver'],
 lab:['Làm thí nghiệm','lab'],bedtime:['Đi ngủ','pajama'],
 polar:['Ngoài trời vùng cực','parka'],prehistoric:['Thời tiền sử','prehistoric'],
 ancientEgypt:['Ai Cập cổ đại','egypt']
}
function chooseOutfit(scene={},previous='base'){
 const {setting,outfit}=scene
 if(setting!=null&&!Object.hasOwn(settings,setting))throw Error('Unknown setting: '+setting)
 const id=outfit&&outfit!=='auto'?outfit:scene.continue===true||!setting?previous:settings[setting][1]
 if(!Object.hasOwn(names.outfit,id))throw Error('Missing outfit: '+id)
 return id
}
function wardrobe(scenes){
 let last='base'
 return scenes.map(scene=>{
  if(scene.actor===false)return null
  last=chooseOutfit(scene,last)
  return last
 })
}
const expedition={astronaut:'Phi hành gia',diver:'Đồ lặn',parka:'Áo vùng cực',prehistoric:'Tiền sử',egypt:'Ai Cập cổ đại'}
Object.assign(names.outfit,expedition)
function costume(o,back){
 const navy='#274665',blue='#75c9ee',orange='#ff783e',teal='#21c4b6'
 const rect=(x,y,w,h,r,c,k=6)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}" stroke-width="${k}"/>`
 const jacket=(c)=>path('M213 460Q300 416 387 460L401 596Q406 628 370 631Q292 644 223 627Q195 622 200 601Z',c)
 let a=''
 if(o==='astronaut'){
  a=rect(181,442,238,145,30,navy,8)+jacket('#ecf4ff')+
  path('M210 573Q300 590 393 573L397 602Q300 623 203 601Z','#99bada',6)+
  rect(273,583,54,27,6,orange,5)+path('M201 452Q300 470 399 452L384 484Q302 504 216 484Z',navy,7)
  a+=back?rect(236,482,128,127,15,'#a9c4d8'):rect(247,504,106,63,12,navy)+rect(259,516,46,16,4,blue,0)+el(330,524,8,8,orange)+path('M261 548H275M288 548H302M315 548H329', 'none',6,white)
 }else if(o==='diver'){
  a=rect(173,427,49,180,23,gold)+rect(379,427,49,180,23,gold)+jacket(navy)+path('M234 447L263 590M366 447L337 590','none',19,teal)+rect(205,575,190,32,10,ink)+rect(277,575,46,32,6,gold)
  a+=back?rect(262,455,76,173,34,gold):el(300,517,24,24,blue,6)+path('M300 517L311 508','none',5)
 }else if(o==='parka'){
  a=jacket('#e85244')+path('M209 507Q308 536 391 509M207 560Q300 586 394 560','none',5,'#a8303b')
  if(!back)a+=path('M300 468V630','none',7)+path('M224 602L259 579M376 602L341 579','none',7)
  a+=path('M214 432Q300 465 386 432Q425 436 399 473Q391 496 366 488Q343 511 317 500Q296 517 271 499Q246 507 228 487Q197 493 194 461Q177 429 214 432Z','#fff4de')
 }else if(o==='prehistoric'){
  a=path('M216 448L259 436L386 518L397 628L348 613L313 645L282 616L229 641L194 614Z','#e59947')
  for(const [x,y] of [[243,487],[264,555],[228,589],[334,588],[353,539]])a+=path(`M${x} ${y}l19 -5 -6 23Z`,'#693c32',3)
  a+=path('M206 459L384 577','none',14,'#613c38')
 }else if(o==='egypt'){
  a=jacket('#fff4d7')+path('M204 441Q300 470 397 441Q378 549 300 561Q221 549 204 441Z',gold)+path('M224 461Q298 591 378 461','none',17,teal)+path('M210 570Q300 593 391 570L398 599Q300 618 202 599Z',gold,6)
  if(!back)a+=path('M280 586H320L332 640H268Z',teal,6)+el(300,522,13,18,'#e75044',5)
 }
 return group('outfit',a)
}
function headGear(o,H,tilt,back,side,turn=0){
 const pivot=`rotate(${tilt} 300 403)`
 if(o==='astronaut'){
  const shape='M201 448C66 419 21 321 54 199C84 90 202 66 294 66C423 58 537 89 556 227C577 350 512 426 399 448Q301 472 201 448Z'
  const shell=path(shape,'#d8f6ff',10)+path('M84 345Q129 449 301 450Q465 453 524 356','none',13,'#75beda')
  const glints=path('M159 117Q200 92 267 92M116 147L129 135','none',13,white)
  const seals=[56,548].map(x=>el(x,287,24,48,'#edf4ff',7)+el(x,287,11,28,'#ff783e',4)).join('')
  return group('helmet-shell',shell,pivot)+H+group('helmet-trim',glints+seals,pivot)
 }
 if(o==='diver'&&!back&&side){
  const mouthX=415-40*turn
  const hose=`M${mouthX} 339Q${mouthX+25} 387 356 409Q282 411 239 451`
  return H+group('breather',path(hose,'none',17)+path(hose,'none',7,'#ffc334')+
   el(mouthX,339,22,16,'#264868',6)+path(`M${mouthX} 332l13 5`,'none',5,'#7ad7df'),pivot)
 }
 if(o==='diver'&&!back&&!side){
  const hose=path('M335 381Q445 384 418 481','none',20)+path('M335 381Q445 384 418 481','none',9,'#ffc334')
  return H+group('breather',hose+el(307,380,31,22,'#264868',6)+path('M295 380H319','none',6,'#7ad7df'),pivot)
 }
 return H
}

const shirts={tee:'#39bbaa',lab:'#eaf3ff',pajama:'#7786df'}
// Right-facing cut of each garment, in the same torso coordinates as body.
function profileClothes(o){
 const shell=(fill,detail)=>path('M254 446Q295 420 351 446Q380 469 379 511L386 604Q384 627 331 630Q230 637 216 603L220 506Q219 464 254 446Z',fill)+detail
 const seam=(d,c=ink)=>path(d,'none',6,c)
 const box=(x,y,w,h,r,fill)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke-width="6"/>`
 const band=(y,c)=>seam(`M222 ${y} Q293 ${y+12} 379 ${y-2}`,c)
 const frontPocket=seam('M340 565Q351 584 370 589')
 const gear={
  hoodie:()=>shell('#ffb514',path('M234 440Q207 412 197 439Q190 467 226 494Q258 507 277 482Q254 468 234 440Z','#e88711',7)+seam('M357 453L361 515','#fff1bb')+frontPocket),
  tee:()=>shell('#39bbaa',band(505,white)+band(542,white)+band(578,white)),
  lab:()=>shell('#eaf3ff',path('M312 438L357 518L378 453L357 438Z','#64bed7',6)+seam('M357 518L365 622')+box(311,527,37,34,5,white)),
  pajama:()=>shell('#7786df',band(474,'#b9bbed')+path('M278 523l7 15 17 2-13 10 4 16-15-9-15 9 4-16-13-10 17-2Z','#ffe898',0)+frontPocket),
  scarf:()=>path('M237 448Q292 466 361 432Q388 457 365 476Q298 504 224 478L202 539L174 527L207 463Q215 445 237 448Z','#ff6557',7),
  astronaut:()=>box(176,453,79,155,21,'#274665')+shell('#ecf4ff',band(581,'#99bada')+box(343,498,35,61,8,'#274665')+seam('M352 516H367','#75c9ee')+band(467,'#274665')),
  diver:()=>box(176,447,62,168,27,'#ffb512')+shell('#274665',seam('M271 455Q290 515 311 584','#21c4b6')+band(578,ink)+el(364,515,13,17,'#75c9ee',5)),
  parka:()=>shell('#e85244',path('M244 441Q297 455 358 426Q384 431 384 453Q383 475 352 482Q266 502 218 473Q198 449 217 440Z','#fff4de',7)+band(535,'#a8303b')+seam('M367 480L372 622')+frontPocket),
  prehistoric:()=>path('M220 471L253 441L283 430L351 481L385 606L355 631L327 619L281 641L244 620L215 629Z','#e59947')+seam('M251 452L363 571','#613c38')+path('M251 518l20 -6 -8 20ZM300 563l16 4 -13 17ZM246 594l17 -5 -9 17Z','#693c32',3),
  egypt:()=>shell('#fff4d7',path('M242 443Q309 453 369 437L380 472Q338 526 260 502Z','#ffb512',7)+seam('M258 478Q329 506 374 463','#21c4b6')+band(575,'#ffb512')+path('M344 585H373L380 626H351Z','#21c4b6',5))
 }
 return o==='base'?'':group('outfit-profile',gear[o]())
}
function clothes(o,back){
 if(Object.hasOwn(expedition,o))return costume(o,back)
 if(o==='base')return ''
 if(o==='scarf')return group('scarf',path('M237 458L223 572L265 580L282 468Z','#d73c4a')+path('M215 431Q291 460 382 427Q407 467 376 475Q314 492 221 478Q203 466 215 431Z','#ff6557')+path('M232 547L264 553','none',6,'#ffebcf'))
 if(o==='hoodie'&&!back)return coat
 const fill=shirts[o]||gold
 let art=path('M226 454Q299 420 375 455L393 601Q389 642 207 619Z',fill)
 if(o==='tee')art+=path('M226 508Q300 522 377 507M221 543Q302 559 381 542M216 580Q302 595 385 579','none',13,white)
 if(o==='lab'&&!back)art+=path('M258 448L300 548L346 445Z','#64bed7',6)+path('M257 452L234 481L300 548L365 477L340 446M300 548V620','none',5)+path('M324 532H370V563Q347 583 324 563Z',white,5)+path('M336 530V511','none',7,'#237dd0')
 if(o==='pajama')for(let i=0;i<6;i++)art+=group('star'+i,path('M0 -14L4 -5L14 -4L6 3L9 13L0 8L-10 13L-7 3L-14 -4L-5 -5Z','#ffe898',0),at(251+i%3*50,490+Math.floor(i/3)*69+i%2*22,12*i))
 if(o==='hoodie')art+=path('M211 437Q290 407 385 434Q386 526 302 538Q214 530 211 437Z','#ffc534')
 return group('outfit',art)
}
function paw(kind){
 let form=path('M-29 4C-32 -28 -9 -40 12 -31Q34 -23 29 9Q26 40 -5 35Q-27 33 -29 4Z',white)+path('M-24 4Q-12 29 24 12Q19 34 -6 31Q-23 27 -24 4Z',shade,0)+path('M-28 1Q-16 12 -10 -2','none',5)
 if(kind==='open')form=path('M-28 18L-45 -9Q-47 -25 -32 -21L-22 -10L-29 -41Q-28 -59 -14 -52L-5 -24L-6 -61Q2 -77 11 -61L13 -26L22 -52Q36 -59 38 -43L31 -12Q48 -32 51 -16Q46 4 33 20Q8 50 -28 18Z',white,7)
 if(kind==='index')form=path('M-26 16Q-39 -11 -13 -21L-11 -63C-9 -85 14 -80 13 -61L14 -23Q41 -21 34 11Q28 36 1 32Q-17 30 -26 16Z',white)+path('M-22 -14Q3 -18 -9 4','none',5)
 if(kind==='thumb')form=path('M-30 20L-32 -12Q-7 -20 -9 -50C-7 -68 12 -60 13 -44L11 -25L32 -25Q47 -18 37 -6Q49 6 35 14Q42 35 3 31Z',white)+path('M23 -6L37 -6M22 12L34 13','none',4)
 return form
}
const defaults={wave:'happy',point:'idea',explain:'curious',think:'think',shrug:'doubt',cheer:'laugh',shock:'panic',read:'focus',phone:'wow',run:'focus',jump:'happy',listen:'curious',thumb:'wink',hip:'smug',reach:'worry'}
const ease=x=>.5-.5*cos(pi*Math.min(1,Math.max(0,x)))
const shoe=path('M-11 20Q-15 -16 20 -14C51 -14 79 3 81 22Z',ink,6)+path('M41 -5Q60 -3 66 9Q44 5 41 -5','#777789',0)
const mix=(a,b,u)=>a+(b-a)*u
const seated={hip:[271,677],knee:[[355,681],[381,694]],ankle:[[350,809],[404,809]],hand:[[339,657],[366,670]],lean:5}
const upright={hip:[300,594],ankle:[[269,809],[309,809]],hand:[[259,620],[330,620]],lean:0}
const runStance=.37
function runFoot(phase){
 const support=phase/runStance
 if(phase<runStance)return {
  x:mix(58,-78,support),lift:0,
  angle:mix(-8,0,ease(support/.24))+31*ease((support-.56)/.44)
 }
 const swing=(phase-runStance)/(1-runStance)
 const x=swing<.38?mix(-78,-98,sin(pi*swing/.76)):mix(-98,58,sin(pi*(swing-.38)/1.24))
 return {x,lift:94*sin(pi*swing)**1.12,angle:mix(31,-8,ease(swing))}
}
function profileAction(p,motion,u,o,f,m,blink,opts) {
 const running=p==='run'
 let {hip,ankle,hand,lean}=upright,knee,sitProgress=0,air=0,roll=[0,0],headNod=0
 if(running){
  const step=u%.5
  const contact=step<runStance
  const compression=contact?sin(pi*step/runStance):0
  const flight=contact?0:sin(pi*(step-runStance)/(.5-runStance))
  hip=[292,592+19*compression-20*flight]
  lean=15+4*compression+2*sin(4*pi*u)
  headNod=2.7*sin(4*pi*(u-.045))
  const phases=[u,(u+.5)%1]
  const feet=phases.map(runFoot)
  ankle=feet.map(({x,lift},i)=>[hip[0]+x+(i?5:-7),809-lift])
  roll=feet.map(foot=>foot.angle)
  hand=phases.map((phase,i)=>{
   const swing=cos(2*pi*(phase-.11))
   return [hip[0]+28-90*swing+(i?9:-10),582-63*Math.max(0,-swing)]
  })
 }else if(p==='walk'){
  const stance=.60,reach=63
  const feet=[0,.5].map(offset=>{
   const phase=(u+offset)%1,planted=phase<stance
   const swing=planted?0:(phase-stance)/(1-stance),support=phase/stance
   const heelFirst=-14,pushOff=23
   const angle=planted?heelFirst*(1-ease(support/.18))+pushOff*ease((support-.64)/.36)
    :mix(pushOff,heelFirst,ease(swing))
   const lift=41*sin(pi*swing)**1.25
   return {x:planted?mix(reach,-reach,support):mix(-reach,reach,ease(swing)),lift,angle,phase}
  })
  const loading=cos(4*pi*(u-.09)),swing=cos(2*pi*(u-.045))
  hip=[295,587+7*loading]
  ankle=feet.map(({x,lift},i)=>[hip[0]+x+(i?4:-9),809-lift])
  roll=feet.map(foot=>foot.angle)
  hand=feet.map(({phase},i)=>{
   const reach=cos(2*pi*(phase-.045)),amplitude=57
   return [hip[0]-amplitude*reach+(i?17:-9),628-Math.max(0,-reach)*13]
  })
  lean=4+2.4*loading+1.5*swing
  headNod=1.6*cos(4*pi*(u-.13))
 }else if(p==='sit'){
  const down=motion==='sitDown'?ease((u-.10)/.72):1
  const reach=motion==='sitDown'?sin(pi*down):0
  hip=[mix(311,seated.hip[0],down),mix(594,seated.hip[1],down)]
  ankle=seated.ankle
  hand=seated.hand.map(([x,y],i)=>[mix(upright.hand[i][0],x,down)+43*reach,mix(upright.hand[i][1],y,down)-33*reach])
  lean=seated.lean*down+20*reach
  knee=seated.knee
  sitProgress=down

 }else{
  const drop=motion==='land'
  const launch=drop?.25:.22,contact=drop?.64:.68
  const flight=Math.max(0,Math.min(1,(u-launch)/(contact-launch)))
  air=drop?-90*(1-flight**2)-25*sin(pi*flight):-104*4*flight*(1-flight)
  const prep=u<launch?sin(pi*u/launch)*24:0
  const absorb=u>=contact?sin(pi*Math.min(1,(u-contact)/.26))*36:0
  hip=[300,594+prep+absorb]
  const tuck=(drop?24:47)*sin(pi*flight)
  ankle=[[271,809-tuck],[328,809-tuck*.7]]
  hand=[[247+66*sin(pi*flight),622-110*sin(pi*flight)-absorb],[336+69*sin(pi*flight),625-112*sin(pi*flight)-absorb*1.3]]
  lean=prep*.26+absorb*.35+8*sin(pi*flight)
 }
 const [hx,hy]=hip
 const torsoTransform=`translate(${hx} ${hy}) rotate(${lean}) scale(.75 1) translate(-300 -601)`
 const shoulder=[hx+sin(lean*pi/180)*111,hy-cos(lean*pi/180)*111]
 const neck=[hx+sin(lean*pi/180)*198,hy-cos(lean*pi/180)*198]
 function leg(i){
  const [x,soleY]=ankle[i],sx=hx+(i?10:-10),sy=hy
  const angle=roll[i],radians=angle*pi/180
  // Roll around the heel or toe on the floor instead of rotating through it.
  const pivotX=angle<0?-8:55,pivotY=15
  const ax=x+pivotX*(1-cos(radians))+pivotY*sin(radians)
  const y=soleY+pivotY*(1-cos(radians))-pivotX*sin(radians)
  const dx=ax-sx,dy=y-sy,d=Math.hypot(dx,dy)
  const bend=Math.sqrt(Math.max(0,109**2-(d/2)**2))
  const naturalKnee=[(sx+ax)/2+dy/d*bend,(sy+y)/2-dx/d*bend]
  const [kx,ky]=knee?naturalKnee.map((v,j)=>mix(v,knee[i][j],sitProgress)):naturalKnee
  const id=i?'near':'far'
  return group('leg-'+id,path(`M${sx} ${sy} L${kx} ${ky} L${ax} ${y}`,'none',20)+group('shoe-'+id,shoe,at(ax,y,angle,.68)))
 }
 function arm(i){
  const [x,y]=hand[i],sx=shoulder[0]+(i?12:-14),sy=shoulder[1]
  const id=i?'near':'far'
  const dx=x-sx,dy=y-sy,d=Math.hypot(dx,dy)||1
  const bend=Math.sqrt(Math.max(0,(running?81:76)**2-d*d/4))
  const ex=(sx+x)/2-dy/d*bend,ey=(sy+y)/2+dx/d*bend
  return group('arm-'+id,path(`M${sx} ${sy} L${ex} ${ey} L${x} ${y}`,'none',18)+group('paw-'+id,paw('fist'),at(x,y,0,.76)))
 }
 const tilt=opts.tilt??(lean*.20+headNod)
 const headArt=headGear(o,portrait('right',f,m,blink,opts.gaze||0,0,tilt,opts.headTurn,u,{nightcap:o==='pajama'}),tilt,false,true,opts.headTurn)
 return group('profile-action',leg(0)+arm(0)+leg(1)+group('profile-body',body+profileClothes(o),torsoTransform)+arm(1)+group('profile-head',headArt,`translate(${neck[0]-300} ${neck[1]-403})`),`translate(0 ${air})`)
}
const sleepViews={overhead:'Từ trên xuống',side:'Ngang mép giường',quarter:'Chéo ba phần tư'}
const sleepStaging={
 overhead:{
  head:[300,302,.8,0,'front'],torso:[300,490,0,.94,1],
  mattress:'M102 147Q102 120 129 118H471Q499 119 500 147L512 807Q512 830 487 833H112Q90 830 90 806Z',
  legs:[['M252 574Q241 633 229 686Q226 723 217 758',217,758,-27],
        ['M350 574Q371 618 386 657Q380 704 359 741',359,741,14]],
  arms:[['M223 454Q175 472 191 525Q194 555 222 559',222,559,-16],
        ['M378 456Q422 475 415 524Q410 553 387 569',387,569,20]],
  pillow:'M122 166Q152 139 294 148Q439 140 475 170Q462 269 475 365Q451 402 298 394Q145 402 122 372Q135 243 122 166Z',
  quilt:'M140 540Q217 518 298 547Q393 572 462 545L488 790Q423 805 359 793Q285 785 221 801Q168 809 127 788Z',
  hem:'M140 540Q217 518 298 547Q393 572 462 545',
  folds:'M169 565Q166 621 155 654M398 574Q410 608 429 626M188 762Q229 733 260 735',
  z:[408,233],bubble:[306,310,18]
 },
 side:{
  head:[162,487,.66,-18,'left'],torso:[300,586,-87,.67,1],
  mattress:'M11 618Q10 608 26 608H574Q586 608 588 623L588 642Q587 652 575 652H25Q11 652 11 639Z',
  legs:[['M374 554Q426 549 469 571L520 584',520,584,10],
        ['M383 580Q424 556 453 585Q474 600 525 607',525,607,3]],
  arms:[['M267 553Q236 574 233 583Q218 590 191 579',191,579,-35],
        ['M281 604Q311 620 344 605Q364 599 379 600',379,600,4]],
  pillow:'M16 579Q47 560 73 536L158 540Q206 549 230 581Q220 610 188 617L52 622Q16 613 16 579Z',
  quilt:'M284 565Q342 548 370 557Q414 519 454 554Q481 571 536 559Q562 579 565 622Q495 636 402 629L279 631Z',
  hem:'M284 565Q342 548 370 557Q414 519 454 554Q481 571 536 559',
  folds:'M306 576Q331 575 352 585M402 553Q416 553 433 568M507 579L531 588',
  z:[130,410],bubble:[415,313,8]
 },
 quarter:{
  head:[180,419,.68,-22,'left3'],torso:[329,520,-69,.86,.89],
  mattress:'M33 391Q100 353 185 350Q220 348 252 370L552 527Q572 538 580 561L579 668Q577 690 546 698Q498 712 454 683L45 502Q25 491 25 469L23 421Q21 398 33 391Z',
  legs:[['M390 521Q442 532 465 558Q494 556 539 575',539,575,15],
        ['M390 555Q427 568 432 610Q458 630 517 641',517,641,18]],
  arms:[['M270 467Q225 481 201 459Q188 447 180 435',180,435,-20],
        ['M277 544Q282 589 245 603Q228 608 207 601',207,601,-10]],
  pillow:'M35 393Q83 353 137 354Q214 323 248 364L303 459Q273 515 221 539Q177 550 141 570Q77 541 44 491Q49 451 35 393Z',
  quilt:'M334 508Q376 489 418 522Q467 540 519 537Q544 542 562 567Q563 618 552 665Q504 680 462 662Q407 647 351 653Q309 613 334 508Z',
  hem:'M334 508Q376 489 418 522Q467 540 519 537Q544 542 562 567',
  folds:'M352 524Q335 575 352 615M400 532Q392 559 398 582M473 645Q498 650 525 640',
  z:[233,320],bubble:[335,310,10]
 }
}
function sleepAction(o,u,angle,bedding){
 const pose=sleepStaging[angle],swell=(1-cos(2*pi*u))*.5
 const [hx,hy,scale,tilt,view]=pose.head,[tx,ty,rotation,sx,sy]=pose.torso
 const torso=group('sleep-torso',body+clothes(o,false),
  `translate(${tx} ${ty}) rotate(${rotation}) scale(${sx*(1+.018*swell)} ${sy}) translate(-300 -500)`)
 const legs=pose.legs.map(([d,x,y,r],i)=>group(i?'sleep-leg-bent':'sleep-leg-extended',
  path(d,'none',20)+group('sleep-shoe-'+i,shoe,at(x,y,r,.58))))
 const arms=pose.arms.map(([d,x,y,r],i)=>group(i?'sleep-arm-rest':'sleep-arm-under',
  path(d,'none',18)+group(i?'sleep-paw':'sleep-paw-under',paw('fist'),at(x,y,r,.67))))
 const radius=8+15*swell,[bx,by,br]=pose.bubble
 const bubble=group('sleep-bubble',path(`M0 0Q7 -2 ${radius*.78} -${radius*.69}C${radius*2.27} -${radius*1.73} ${radius*2.48} ${radius*.94} ${radius*.91} ${radius*.75}Q7 ${radius*.48} 0 0Z`,'#d1effb',4,'#527a9a')+
  el(radius*1.48,-radius*.32,3+radius*.13,3+radius*.16,white),at(bx,by,br))
 const portraitArt=headGear(o,portrait(view,'sleep','auto',false,0,0,0,0,u,{nightcap:o==='pajama',bubble}),0,false,view==='left')
 const headArt=group('sleep-head',portraitArt,`translate(${hx} ${hy}) rotate(${tilt}) scale(${scale}) translate(-300 -300)`)
 const mattress=bedding?group('sleep-mattress',path(pose.mattress,'#e8edf7',6,'#79839c')):''
 const pillow=bedding?group('sleep-pillow',path(pose.pillow,'#fff5dc',6,'#8a6668')):''
 const quilt=bedding?group('sleep-quilt',path(pose.quilt,'#518aab',7,'#29243b')+
  path(pose.hem,'none',12,'#9ed8d5')+path(pose.folds,'none',5,'#386780'),
  at(0,-2*swell)):''
 return group('sleeping-character',mattress+pillow+legs[0]+torso+legs[1]+quilt+arms[0]+arms[1]+headArt)
}
function sleepEffects(u,mirrored,angle){
 const [baseX,y]=sleepStaging[angle].z,x=mirrored?600-baseX:baseX,side=mirrored?-1:1
 const z=path('M-12 -12H12L-12 12H12','none',7,'#534877')
 return [0,1/3,2/3].map((offset,i)=>{
  const age=(u+offset)%1,fade=sin(pi*age)**.75
  return `<g id="sleep-z-${i}" opacity="${fade}" transform="${at(x+side*55*age,y-26-138*age,side*8*(age-.5),.55+.75*age)}">${z}</g>`
 }).join('')
}
const oneShot=['land','sitDown']
const faceLeft=(art,view)=>['left','left3'].includes(view)?group('facing-left',art,'translate(600 0) scale(-1 1)'):art
function render(opts={}){
 const motion=opts.motion||'still',t=opts.t||0,u=oneShot.includes(motion)?Math.min(1,Math.max(0,t/span[motion])):((t/span[motion])%1+1)%1,a=u*2*pi
 let p=motion==='still'||['idle','look','nod'].includes(motion)?opts.pose||'stand':motion==='startle'?'shock':motion==='land'?'jump':motion==='sitDown'?'sit':motion
 const sleep=motion==='sleep'||p==='sleep'
 let v=opts.view||(['walk','run'].includes(motion)?'right':'front'),o=chooseOutfit(opts),f=opts.face||(motion==='land'?(u<.64?'wow':'focus'):defaults[p])||'neutral',m=opts.mouth||'auto'
 const headTurn=opts.headTurn??(v.endsWith('3')?1:0)
 if(!Number.isFinite(headTurn)||headTurn<0||headTurn>1)throw Error('headTurn: expected 0–1')
 const blink=opts.blink??(motion!=='still'&&Math.abs(u-.78)<.025)
 for(let [k,x] of Object.entries({motion,pose:p,face:f,view:v,outfit:o,mouth:m}))if(!Object.hasOwn(names[k],x))throw Error(`${k}: ${x}`)
 if(sleep){
  const angle=opts.sleepView??(v.endsWith('3')?'quarter':v==='left'||v==='right'?'side':'overhead')
  if(!Object.hasOwn(sleepViews,angle))throw Error(`sleepView: ${angle}`)
  return wrap(faceLeft(sleepAction(o,u,angle,opts.sleepBedding===true),v)+
   sleepEffects(u,['left','left3'].includes(v),angle))
 }
 if(['walk','run','sit','jump'].includes(p)){
  const phase=motion==='still'?(p==='jump'?.45:p==='walk'||p==='run'?.18:0):u
  return wrap(faceLeft(profileAction(p,motion,phase,o,f,m,blink,{...opts,headTurn}),v))
 }
 const mirrorProfile=v==='left'
 if(mirrorProfile)v='right'
 if(motion==='still'&&p==='stand'&&v==='front'&&f==='neutral'&&m==='auto'&&!blink&&!opts.gaze&&!opts.tilt&&['base','hoodie'].includes(o))return (o==='base'?base:hood).replace(originalEars,()=>earPair('front'))
 const cycle=motion!=='still'
 const pulse=cycle?ease(u*4)*ease((1-u)*4):1
 let y=cycle?2*sin(2*a):0,tilt=opts.tilt??-4,dx=opts.gaze||0,dy=0,L=[166,626,0,'fist'],R=[434,626,0,'fist'],prop='',front=false
 if(motion==='nod'){y+=15*sin(a)**2;tilt+=7*sin(a)**2;dy+=9*sin(a)**2}
 if(motion==='look'){dx=17*sin(a);tilt+=5*sin(a)}
 if(p==='wave'){R=[524+8*cos(a),390+9*sin(a),18+23*sin(2*a),'open'];tilt=-7;front=true}
 if(p==='point'){R=[516,562-168*pulse,38+47*(1-pulse),'index'];tilt=-9*pulse;dx=10;dy=-8}
 if(p==='explain'){R=[507,491,62,'open'];L=[226,565,-25,'fist'];front=true}
 if(p==='think'){R=[331,414,7,'index'];L=[319,541,50,'fist'];front=true;tilt=6;if(cycle){const k=ease((u-.48)/.14)*ease((1-u)/.14);R=[331+181*k,414-25*k-60*sin(pi*k),7+2*k,'index'];f=opts.face||(k>.52?'idea':'think');tilt=6-14*k;L=[319-152*k,541+83*k,50*(1-k),'fist'];dx=9*k}}
 if(p==='shrug'){L=[76,554-96*pulse,-57,'open'];R=[524,554-96*pulse,57,'open'];tilt=6*pulse}
 if(p==='hip'||p==='thumb'){L=[213,567,0,'fist'];R=p==='hip'?[384,567,0,'fist']:[470,477,8,'thumb'];front=true}
 if(p==='shock'||p==='cheer'){L=[74,363,-12,'open'];R=[530,363,14,'open'];if(p==='shock'){L=[143,405,-18,'open'];R=[465,400,20,'open'];front=true;if(cycle){let k=ease(u*9)*ease((1-u)*2);y+=-29*k;L[1]+=210*(1-k);R[1]+=210*(1-k);f=opts.face||(k>.54?'panic':'neutral')}}}
 if(p==='reach'){L=[442,552,58,'open'];R=[520,510,68,'open'];front=true;dx=12}
 if(p==='listen'){R=[489,351,20,'open'];front=true;tilt=7}
 if(p==='read'||p==='phone'){
  front=true;dy=11;dx=cycle?10*sin(2*a):0
  if(p==='read'){
   L=[197,558,0,'fist'];R=[403,558,0,'fist']
   prop=group('book',path('M191 468Q248 458 300 490Q355 459 409 468L409 587Q350 578 300 603Q250 578 191 587Z','#3c75bc')+path('M197 477Q248 470 300 500Q356 469 403 477','none',8,white)+path('M300 500V599','none',5)+el(350,536,22,22,'#ffcf46')+path('M320 552L380 522','none',5,'#fff1b8'))
  }else{
   R=[364,544,0,'fist'];prop=group('phone','<rect x="301" y="447" width="78" height="132" rx="14" fill="#4864ae"/>'+el(319,467,7,7)+el(340,511,10,10,white), 'rotate(9 340 511)');dx=8
  }
 }
 const side=v==='left'||v==='right',back=v==='back'
 const lx=side?264:201,rx=side?346:383
 if(side&&p==='stand')R=[305,607,0,'fist']
 let legs=''
 for(let j of [-1,1]){
  const x=j<0?lx:rx,z=801,k=j<0?252:351
  const id=j<0?'left':'right'
  legs+=group('leg-'+id,path(`M${k} ${601+y} Q${(k+x)/2} ${(606+y+z)*.5} ${x} ${z}`,'none',20)+group('shoe-'+id,shoe,at(x,z,0,side?(v==='left'?-1:1):j,1)))
 }
 let arms='',hands=''
 for(let j of [-1,1]){
  const [x,z,r,type]=j===-1?L:R,id=j===-1?'left':'right'
  if(side&&j===-1)continue
  let elbow=x<300?x-33:x+33
  if(p==='hip'||p==='thumb'||p==='explain')elbow=300+j*174
  if(p==='think')elbow=j<0?151:412
  if(p==='reach')elbow=j<0?270:467
  if(side)elbow=v==='left'?335:265
  let d=`M${side?302:300+j*79} 490 Q${elbow} ${z<510?575:552} ${x} ${z}`
  arms+=group('arm-'+id,path(d,'none',18))
  hands+=group('paw-'+id,paw(type),at(x,z,r,j,1))
 }
 let torso=body+(side?profileClothes(o):clothes(o,back)),H=portrait(v,f,m,blink,dx,dy,tilt,headTurn,u,{nightcap:o==='pajama'})
 H=headGear(o,H,tilt,back,side,headTurn)
 if(side)torso=group('profile-body',torso,'translate(52 0) scale(.83 1)')
 if(back)front=false
 const actor=legs+group('upper',(!front&&!side?arms:'')+torso+H+(front||side?arms:'')+prop+hands,`translate(0 ${y})`)
 return wrap(mirrorProfile?faceLeft(actor,'left'):actor)
}
return {names,render,span,oneShot,sleepViews,settings,chooseOutfit,wardrobe}


})("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1200\" height=\"1800\" viewBox=\"0 0 600 900\" fill=\"none\" stroke=\"#17161d\" stroke-linejoin=\"round\" stroke-linecap=\"round\" stroke-width=\"9\">\n<title>Mèo que • Dáng đứng cơ bản</title>\n<g id=\"legs\" stroke-width=\"20\">\n <g id=\"leg-left\"><path d=\"M252 603 Q237 690 202 802\"/><g stroke-width=\"7\"><path fill=\"#1b1a20\" d=\"M213 821Q170 826 113 825C113 794 161 777 193 793Q213 801 213 821Z\"/><path stroke=\"none\" fill=\"#686875\" d=\"M137 807C138 800 153 795 162 799Q163 805 144 809Q136 812 137 807\"/></g></g>\n <g id=\"leg-right\"><path d=\"M351 605Q364 706 383 802\"/><g stroke-width=\"7\"><path fill=\"#1b1a20\" d=\"M372 821Q370 791 406 789C443 786 469 804 470 824Q422 826 372 821Z\"/><path stroke=\"none\" fill=\"#686875\" d=\"M425 798Q445 799 450 811Q428 808 425 798\"/></g></g>\n</g>\n<g id=\"arms\" stroke-width=\"18\">\n <g id=\"arm-left\"><path d=\"M221 489Q180 540 166 604\"/>\n <g id=\"paw-left\" stroke-width=\"8\" fill=\"white\"><path d=\"M173 594C153 581 130 606 132 629C132 650 149 666 171 660C192 656 195 641 192 626C202 609 187 591 173 594Z\"/><path stroke=\"none\" fill=\"#dfdce8\" d=\"M137 625Q148 654 186 639Q181 659 160 657Q138 654 137 625Z\"/><path stroke-width=\"5\" d=\"M192 626Q181 638 174 620\"/></g></g>\n <g id=\"arm-right\"><path d=\"M379 489Q415 532 434 602\"/>\n <g id=\"paw-right\" stroke-width=\"8\" fill=\"white\"><path d=\"M428 594C451 584 468 607 467 628C466 652 447 665 426 660C405 655 405 639 408 625C396 608 414 590 428 594Z\"/><path stroke=\"none\" fill=\"#dfdce8\" d=\"M412 640Q450 653 462 621Q461 654 439 657Q421 659 412 640Z\"/><path stroke-width=\"5\" d=\"M408 625Q420 638 426 620\"/></g></g>\n</g>\n<g id=\"torso\">\n <path fill=\"#fff\" d=\"M257 425Q298 403 344 425Q382 449 382 504L386 581C389 620 357 626 301 626C242 626 209 618 214 581L218 506Q216 455 257 425Z\"/>\n <path fill=\"#e3e1eb\" stroke=\"none\" d=\"M222 496Q235 584 268 598Q316 616 380 593C376 617 347 621 301 621Q213 622 219 581Z\"/>\n</g>\n<g id=\"outfit\"></g>\n<g id=\"head\" transform=\"rotate(-4 300 298)\">\n <g id=\"ears\">\n <path fill=\"#fff\" d=\"M119 280C87 259 61 177 78 167Q114 146 226 203Z\"/>\n <path fill=\"#dcdbe7\" stroke=\"none\" d=\"M80 178Q85 228 128 253L119 273Q84 244 80 178\"/>\n <path fill=\"#ffa29c\" stroke=\"none\" d=\"M97 188Q107 177 194 212L129 254Q103 225 97 188\"/>\n <path fill=\"#fff\" d=\"M368 182Q445 101 475 110C492 115 506 187 487 259Z\"/>\n <path fill=\"#ffa39d\" stroke=\"none\" d=\"M405 182Q447 136 467 133Q487 188 475 220Z\"/>\n </g>\n <path id=\"face\" fill=\"#fff\" d=\"M102 307C103 224 189 154 303 155C412 148 498 206 508 293C519 392 438 450 313 453C195 458 97 405 102 307Z\"/>\n <path fill=\"#e3e1eb\" stroke=\"none\" d=\"M122 248C105 341 164 418 294 428Q428 438 491 354C469 411 398 448 307 449C177 452 68 383 122 248Z\"/>\n <path id=\"forelock\" fill=\"#fff\" stroke-width=\"8\" d=\"M265 179Q252 170 236 169C247 145 287 142 315 110Q325 130 311 153Q332 145 349 149Q348 166 329 182\"/>\n <g id=\"whiskers\" stroke-width=\"6.8\">\n <path d=\"M80 309Q113 298 156 305M95 359Q124 340 162 338M459 296Q496 285 529 290M463 330Q502 328 526 342\"/>\n </g>\n <g id=\"neutral-eyes\" stroke=\"none\" fill=\"#17161d\">\n <ellipse cx=\"242\" cy=\"280\" rx=\"19\" ry=\"31\"/><ellipse cx=\"369\" cy=\"275\" rx=\"19\" ry=\"31\"/>\n <g fill=\"#fff\"><ellipse cx=\"236\" cy=\"269\" rx=\"6\" ry=\"8\"/><ellipse cx=\"363\" cy=\"264\" rx=\"6\" ry=\"8\"/></g>\n </g>\n <path id=\"mouth\" stroke-width=\"7\" d=\"M294 331L320 330\"/>\n</g>\n</svg>\n","<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1200\" height=\"1800\" viewBox=\"0 0 600 900\" fill=\"none\" stroke=\"#17161d\" stroke-linejoin=\"round\" stroke-linecap=\"round\" stroke-width=\"9\">\n<title>Mèo que • Dáng đứng cơ bản</title>\n<g id=\"legs\" stroke-width=\"20\">\n <g id=\"leg-left\"><path d=\"M252 603 Q237 690 202 802\"/><g stroke-width=\"7\"><path fill=\"#1b1a20\" d=\"M213 821Q170 826 113 825C113 794 161 777 193 793Q213 801 213 821Z\"/><path stroke=\"none\" fill=\"#686875\" d=\"M137 807C138 800 153 795 162 799Q163 805 144 809Q136 812 137 807\"/></g></g>\n <g id=\"leg-right\"><path d=\"M351 605Q364 706 383 802\"/><g stroke-width=\"7\"><path fill=\"#1b1a20\" d=\"M372 821Q370 791 406 789C443 786 469 804 470 824Q422 826 372 821Z\"/><path stroke=\"none\" fill=\"#686875\" d=\"M425 798Q445 799 450 811Q428 808 425 798\"/></g></g>\n</g>\n<g id=\"arms\" stroke-width=\"18\">\n <g id=\"arm-left\"><path d=\"M221 489Q180 540 166 604\"/>\n <g id=\"paw-left\" stroke-width=\"8\" fill=\"white\"><path d=\"M173 594C153 581 130 606 132 629C132 650 149 666 171 660C192 656 195 641 192 626C202 609 187 591 173 594Z\"/><path stroke=\"none\" fill=\"#dfdce8\" d=\"M137 625Q148 654 186 639Q181 659 160 657Q138 654 137 625Z\"/><path stroke-width=\"5\" d=\"M192 626Q181 638 174 620\"/></g></g>\n <g id=\"arm-right\"><path d=\"M379 489Q415 532 434 602\"/>\n <g id=\"paw-right\" stroke-width=\"8\" fill=\"white\"><path d=\"M428 594C451 584 468 607 467 628C466 652 447 665 426 660C405 655 405 639 408 625C396 608 414 590 428 594Z\"/><path stroke=\"none\" fill=\"#dfdce8\" d=\"M412 640Q450 653 462 621Q461 654 439 657Q421 659 412 640Z\"/><path stroke-width=\"5\" d=\"M408 625Q420 638 426 620\"/></g></g>\n</g>\n<g id=\"torso\">\n <path fill=\"#fff\" d=\"M257 425Q298 403 344 425Q382 449 382 504L386 581C389 620 357 626 301 626C242 626 209 618 214 581L218 506Q216 455 257 425Z\"/>\n <path fill=\"#e3e1eb\" stroke=\"none\" d=\"M222 496Q235 584 268 598Q316 616 380 593C376 617 347 621 301 621Q213 622 219 581Z\"/>\n</g>\n<g id=\"outfit\"><g id=\"hoodie\">\n <path fill=\"#e88711\" d=\"M191 488Q166 474 180 439Q190 401 299 400Q403 402 421 440Q438 482 395 503Q287 558 191 488Z\"/>\n <path fill=\"#ffb514\" d=\"M233 461C217 494 217 537 209 593Q205 616 219 622Q276 644 374 625Q393 621 389 599L378 489Q372 456 348 452Z\"/>\n <path fill=\"#e68a13\" stroke=\"none\" d=\"M230 484Q246 496 267 502L301 523Q317 505 348 502Q370 502 375 490L374 467L242 464ZM224 530Q232 613 270 615Q309 621 381 610Q387 621 341 625Q276 634 222 618Q208 615 216 582Z\"/>\n <path stroke=\"#cc7613\" stroke-width=\"5\" d=\"M248 571Q253 583 234 593M348 571Q345 582 362 593\"/>\n <g id=\"cords\" stroke-width=\"6\">\n <path d=\"M280 483Q276 512 279 538M332 483Q339 515 338 534\" stroke-width=\"10\"/>\n <path d=\"M280 483Q276 512 279 538M332 483Q339 515 338 534\" stroke=\"white\" stroke-width=\"4\"/>\n <rect x=\"270\" y=\"532\" width=\"18\" height=\"24\" rx=\"9\" fill=\"white\"/><rect x=\"329\" y=\"528\" width=\"18\" height=\"24\" rx=\"9\" fill=\"white\"/>\n </g>\n <path fill=\"#ffb811\" d=\"M183 482C157 441 193 415 247 425Q300 431 305 460Q351 406 410 431C435 445 432 475 399 486Q378 464 313 503Q309 506 305 502C267 467 209 464 197 492Q187 489 183 482Z\"/>\n <path fill=\"#ffda56\" stroke=\"none\" d=\"M183 462Q178 428 235 430L279 447Q205 428 183 462ZM324 460Q374 420 406 436Q371 434 324 460\"/>\n <path stroke-width=\"6\" d=\"M305 502Q301 479 287 467\"/>\n</g>\n</g>\n<g id=\"head\" transform=\"rotate(-4 300 298)\">\n <g id=\"ears\">\n <path fill=\"#fff\" d=\"M119 280C87 259 61 177 78 167Q114 146 226 203Z\"/>\n <path fill=\"#dcdbe7\" stroke=\"none\" d=\"M80 178Q85 228 128 253L119 273Q84 244 80 178\"/>\n <path fill=\"#ffa29c\" stroke=\"none\" d=\"M97 188Q107 177 194 212L129 254Q103 225 97 188\"/>\n <path fill=\"#fff\" d=\"M368 182Q445 101 475 110C492 115 506 187 487 259Z\"/>\n <path fill=\"#ffa39d\" stroke=\"none\" d=\"M405 182Q447 136 467 133Q487 188 475 220Z\"/>\n </g>\n <path id=\"face\" fill=\"#fff\" d=\"M102 307C103 224 189 154 303 155C412 148 498 206 508 293C519 392 438 450 313 453C195 458 97 405 102 307Z\"/>\n <path fill=\"#e3e1eb\" stroke=\"none\" d=\"M122 248C105 341 164 418 294 428Q428 438 491 354C469 411 398 448 307 449C177 452 68 383 122 248Z\"/>\n <path id=\"forelock\" fill=\"#fff\" stroke-width=\"8\" d=\"M265 179Q252 170 236 169C247 145 287 142 315 110Q325 130 311 153Q332 145 349 149Q348 166 329 182\"/>\n <g id=\"whiskers\" stroke-width=\"6.8\">\n <path d=\"M80 309Q113 298 156 305M95 359Q124 340 162 338M459 296Q496 285 529 290M463 330Q502 328 526 342\"/>\n </g>\n <g id=\"neutral-eyes\" stroke=\"none\" fill=\"#17161d\">\n <ellipse cx=\"242\" cy=\"280\" rx=\"19\" ry=\"31\"/><ellipse cx=\"369\" cy=\"275\" rx=\"19\" ry=\"31\"/>\n <g fill=\"#fff\"><ellipse cx=\"236\" cy=\"269\" rx=\"6\" ry=\"8\"/><ellipse cx=\"363\" cy=\"264\" rx=\"6\" ry=\"8\"/></g>\n </g>\n <path id=\"mouth\" stroke-width=\"7\" d=\"M294 331L320 330\"/>\n</g>\n</svg>\n");
if(typeof module!=="undefined")module.exports=MeoQue;