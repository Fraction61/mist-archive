// Versioned, locally generated 2D cel-shaded illustrations. Legacy art remains available for rollback.
const portraitGifts={shane:['silver','jacket','ring'],lora:['scarf','goggles'],selene:['brooch','coat'],eve:['ribbon','gloves']};
const portraitNames={shane:'赛恩',lora:'洛拉',selene:'塞琳',eve:'伊芙'};
export function portrait(id,equipped='',appearance='default',fullbody=false) {
 if(!portraitGifts[id]) return portraitLegacy(id,equipped);
 if(id==='lora'&&equipped==='scarf'&&appearance!=='sp'&&appearance!=='braids') return `<img class="illustrated-portrait" src="assets/portraits-lora-gifts-v3/lora-mask.png" alt="洛拉 · 灰色军用布口罩 · 书架背景半身立绘" decoding="async" fetchpriority="high">`;
 if(id==='lora'&&appearance!=='braids'){
  const file=appearance==='sp'?'lora-sp-fullbody':equipped==='scarf'?'lora-scarf-fullbody':equipped==='goggles'?'lora-goggles':fullbody?'lora-fullbody':'lora-base';
  const isFull=fullbody&&file.includes('fullbody');
  return `<img class="illustrated-portrait ${isFull?'fullbody-portrait':''}" src="assets/portraits-lora-v7/${file}.png" alt="洛拉${appearance==='sp'?' SP · 侧编低马尾':equipped==='scarf'?' · 红围巾':equipped==='goggles'?' · 护目镜':''} · 灰蓝色眼睛立绘" decoding="async" fetchpriority="high">`;
 }
 const variant=portraitGifts[id].includes(equipped)?equipped:'base';
 const folder=id==='selene'?'portraits-v2':id==='eve'?'portraits-v3':id==='shane'?'portraits-v5':'portraits-v4';
 const form=id==='lora'&&appearance==='braids'?'braids-':'';
 if(fullbody&&variant==='base'&&!form) return `<img class="illustrated-portrait fullbody-portrait" src="assets/portraits-fullbody-v1/${id}-base.png" alt="${portraitNames[id]}的全身二维平涂立绘" decoding="async" fetchpriority="high">`;
 return `<img class="illustrated-portrait" src="assets/${folder}/${id}-${form}${variant}.png" alt="${portraitNames[id]}的精细二维平涂立绘${form?' · 低马尾单侧编发':''}${variant==='base'?'':' · 专属服饰'}" decoding="async" fetchpriority="high">`;
}
export function portraitLegacy(id,equipped='') {
 const colors={shane:['#39483e','#9da98e','#171e1d'],lora:['#755139','#c5aa7a','#493524'],selene:['#374954','#c0cdd2','#232e42'],eve:['#563d4c','#c6a795','#392331']};
 const [bg,accent,cloth]=colors[id]||colors.shane;
 const is=id==='shane',pilot=id==='lora',moon=id==='selene';
 const hair=is?'#192124':pilot?'#9d4f33':moon?'#c0c4b9':'#202428';
 return `<svg viewBox="0 0 320 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${id}的原创矢量立绘"><defs><linearGradient id="b${id}" x2="0" y2="1"><stop stop-color="${bg}"/><stop offset="1" stop-color="#192426"/></linearGradient><linearGradient id="s${id}" x2=".7" y2="1"><stop stop-color="#e5c8ae"/><stop offset="1" stop-color="#b99179"/></linearGradient><pattern id="p${id}" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M14 0V28M0 14H28" stroke="${accent}" stroke-width=".4" opacity=".2"/></pattern></defs>
 <path fill="url(#b${id})" d="M0 0H320V400H0z"/><path fill="url(#p${id})" d="M0 0H320V400H0z"/><circle cx="160" cy="146" r="111" fill="none" stroke="${accent}" opacity=".32"/><circle cx="160" cy="146" r="99" fill="none" stroke="${accent}" opacity=".14"/><path d="M36 298V70L160 22 284 70V298M53 285V85L160 42 267 85V285" stroke="${accent}" fill="none" opacity=".23"/>
 ${!is?`<path d="M86 149Q73 76 159 68Q244 72 239 160L252 348H68Z" fill="${hair}"/>`:''}
 <path d="M45 400L58 314Q72 279 128 263L196 264Q251 280 268 316L281 400" fill="${cloth}"/>
 <path d="M135 220L133 267 160 299 190 263 183 217" fill="url(#s${id})"/><path d="M135 231Q159 255 183 231L185 249Q158 270 134 251" fill="#926d61" opacity=".3"/>
 <path d="M99 133Q98 83 160 80Q224 88 222 145L213 201Q200 240 164 247Q132 243 112 209Z" fill="url(#s${id})"/>
 <path d="M101 157Q83 144 92 174L109 190M219 154Q236 142 226 173L213 190" fill="#c6a189"/>
 <path d="M113 165Q128 156 141 165M177 164Q194 153 208 161" fill="none" stroke="#584743" stroke-width="3"/>
 <path d="M117 170Q128 176 140 169M178 169Q191 174 204 166" fill="none" stroke="#343d3b" stroke-width="2"/>
 <circle cx="130" cy="169" r="3" fill="${moon?'#687e8f':'#574b3a'}"/><circle cx="190" cy="168" r="3" fill="${moon?'#687e8f':'#574b3a'}"/>
 <path d="M159 172L154 197 164 198" fill="none" stroke="#a47e69" stroke-width="1.6"/><path d="M144 217Q160 ${is?'223':'220'} 180 213" fill="none" stroke="#8c5e58" stroke-width="2"/>
 ${is?`<path d="M91 169Q77 127 93 91L111 95 119 70 139 79 160 60 177 73 198 69Q242 95 229 158L213 179 210 120 192 148 190 107 163 146 166 111 131 152 141 114 110 165 104 143Z" fill="${hair}"/><path d="M111 102L139 91M156 85L175 79M187 96L204 101" stroke="#4a5050" opacity=".55"/><path d="M82 304L124 265 151 305 121 329 139 400M240 303L198 264 169 304 204 333 183 400" stroke="#59635c" stroke-width="2" fill="#222a29"/><path d="M126 272L159 348 191 270 168 310 151 309Z" fill="#111b1b"/><path d="M143 279Q162 310 181 279M163 300V318" fill="none" stroke="#b6bdb4" stroke-width="1.5"/><circle cx="163" cy="319" r="3" fill="#bfc6bb"/>`:pilot?`<path d="M91 162Q75 99 121 78Q176 46 220 95L235 168 204 136 183 107 166 127 156 95 121 145 121 114Z" fill="${hair}"/><path d="M95 139Q68 188 86 251L71 302 109 280 117 212M222 127Q245 163 232 213L253 283 224 273 211 202" fill="${hair}"/><path d="M96 114Q166 61 224 114" stroke="#483f32" stroke-width="12" fill="none"/><ellipse cx="131" cy="97" rx="24" ry="15" fill="#444c44" stroke="#b49a65" stroke-width="5"/><ellipse cx="190" cy="95" rx="24" ry="15" fill="#444c44" stroke="#b49a65" stroke-width="5"/><path d="M86 298L124 262 151 302 125 335M234 298L195 262 169 302 200 335" fill="#a28a63"/>`:moon?`<path d="M89 167L85 121Q95 65 162 67Q231 70 235 135L229 225 203 209 211 133 193 110 185 144 169 108 147 142 141 105 117 139 113 218 91 224Z" fill="${hair}"/><path d="M116 274L160 305 201 272 211 400H106Z" fill="#28354b"/><path d="M123 267L160 292 193 266 183 300 160 314 137 301Z" fill="#45556a"/><path d="M164 306a10 10 0 1 0 8 13a8 8 0 1 1-8-13" fill="#d2c6a5"/>`:`<path d="M88 161Q72 92 131 73Q204 53 229 113L237 309 214 299 211 146 111 148 105 307 82 317Z" fill="${hair}"/><path d="M113 103L111 147H210L205 104" fill="${hair}"/><path d="M118 269L160 298 200 268 213 400H106Z" fill="#693b49"/><path d="M124 268L150 287 139 306 117 282M194 268L169 287 180 306 205 282" fill="#dacbb2"/><path d="M158 295V400" stroke="#b18e77"/><circle cx="158" cy="316" r="3" fill="#b99e75"/><circle cx="158" cy="341" r="3" fill="#b99e75"/>`}
 ${equipped==='silver'?'<path d="M134 279Q158 336 187 279" stroke="#d4d8cf" stroke-width="3" fill="none"/><circle cx="162" cy="324" r="5" fill="#ced8d2"/>':''}
 ${equipped==='jacket'?'<path d="M64 323L105 300 119 400H60M257 323L214 299 199 400H271" fill="#36423e"/><path d="M79 345L103 339M223 340L250 346" stroke="#b6b6a1" stroke-width="3"/>':''}
 ${equipped==='ring'?'<path d="M219 370Q200 333 183 347L165 375 169 400H241" fill="#c6a58a"/><path d="M193 359L204 365" stroke="#d0d5cd" stroke-width="5"/>':''}
 ${equipped==='scarf'?'<path d="M126 261Q158 286 196 260L205 287 152 308 121 283 142 400H177L159 310" fill="#ae5d46"/>':''}
 ${equipped==='goggles'?'<path d="M108 97L153 93M168 92L212 91" stroke="#dfc38a" stroke-width="4"/>':''}
 ${equipped==='brooch'?'<circle cx="198" cy="322" r="14" fill="#aab6bf"/><circle cx="202" cy="318" r="10" fill="#33455a"/>':''}
 ${equipped==='coat'?'<path d="M120 266L66 315 51 400H132L158 308 198 267 253 315 271 400H191L158 308" fill="#42546c"/><path d="M70 351L78 351M82 371L90 371M228 346L236 346M245 375L253 375" stroke="#c3bda0"/>':''}
 ${equipped==='ribbon'?'<path d="M89 215L69 197 65 229 88 225 73 259 93 247 112 261 107 225 127 228 126 199 100 217" fill="#8c435b"/>':''}
 ${equipped==='gloves'?'<path d="M217 400L202 355 183 341 174 347 183 376 180 400" fill="#d4c9af"/><path d="M182 356L202 362M186 368L207 374" stroke="#a99f8e"/>':''}
 <path d="M15 15H55M15 15V55M305 15H265M305 15V55M15 385H55M15 385V345M305 385H265M305 385V345" fill="none" stroke="${accent}" opacity=".5"/><path d="M0 384Q160 352 320 384V400H0Z" fill="#142320" opacity=".28"/></svg>`;
}
export const clock=`<svg viewBox="0 0 500 400" xmlns="http://www.w3.org/2000/svg"><defs><radialGradient id="glow"><stop stop-color="#c7ae73" stop-opacity=".19"/><stop offset="1" stop-color="#c7ae73" stop-opacity="0"/></radialGradient></defs><circle cx="274" cy="198" r="192" fill="url(#glow)"/><g fill="none" stroke="#bea67a"><circle cx="274" cy="198" r="135" opacity=".5"/><circle cx="274" cy="198" r="126" opacity=".2"/><circle cx="274" cy="198" r="111" opacity=".5"/><ellipse cx="274" cy="198" rx="165" ry="58" transform="rotate(-35 274 198)" opacity=".3"/><ellipse cx="274" cy="198" rx="163" ry="57" transform="rotate(35 274 198)" opacity=".25"/><path d="M274 71V88M401 198H384M274 325V308M147 198H164M274 198L235 142M274 198L344 167" stroke-width="2"/><path d="M274 43V60M274 336V353M120 198H137M411 198H428"/><circle cx="274" cy="198" r="7"/><path d="M274 353L264 370 274 386 284 370ZM274 11L264 28 274 43 284 28Z" opacity=".7"/></g><g fill="#bea67a" font-family="Georgia" font-size="19" opacity=".75"><text x="264" y="107">Ⅻ</text><text x="363" y="205">Ⅲ</text><text x="267" y="300">Ⅵ</text><text x="172" y="205">Ⅸ</text></g></svg>`;
