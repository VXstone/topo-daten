/* PDF-Export (Daniel 27.12.2026): schreibt den Plan als Vektor-PDF, eine Seite, lange Seite höchstens A2.
   Bewusst ohne Bibliothek: die Pläne brauchen nur rect/circle/ellipse/line/polyline/polygon/path (M L H V Q C Z) und text.
   Unbekanntes wird nicht still weggelassen, sondern bricht mit einer Meldung ab. Schrift: pdf_schrift.json (pdf_schrift.py). */
async function planPdf(svgText, titel, SCHRIFT){
  const wurzel=new DOMParser().parseFromString(svgText,"image/svg+xml").documentElement;
  if(wurzel.nodeName!=="svg")throw new Error("Plan nicht lesbar");
  const vb=(wurzel.getAttribute("viewBox")||"").split(/[\s,]+/).map(Number);
  if(vb.length!==4||!vb.every(isFinite))throw new Error("viewBox fehlt");
  const [X,Y,W,H]=vb, S=Math.min(.75,1684/Math.max(W,H));   // lange Seite höchstens A2 (1684 pt): grosse Seiten (Olten 8282 pt) zeigte das iPhone abgeschnitten (Daniel 27.12.2026)
  const z=v=>{if(!isFinite(v))throw new Error("ungültige Zahl");return String(+(+v).toFixed(3))};
  const zahlen=s=>(s||"").match(/[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/gi)?.map(Number)||[];
  const out=[], deck=new Map(), benutzt={"400":new Map(),"600":new Map()};
  const farbe=c=>{
    if(c==="black")c="#000";if(c==="white")c="#fff";
    let m=/^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(c);if(!m)throw new Error("Farbe "+c);
    m=m[1].length===3?[...m[1]].map(d=>d+d):m[1].match(/../g);return m.map(h=>z(parseInt(h,16)/255)).join(" ")};
  const ERBE=["fill","stroke","stroke-width","stroke-linecap","stroke-linejoin","stroke-dasharray","stroke-opacity","fill-opacity","stroke-miterlimit","font-size","font-weight","text-anchor"];
  const START={fill:"#000",stroke:"none","stroke-width":"1","stroke-linecap":"butt","stroke-linejoin":"miter","stroke-dasharray":"none","stroke-opacity":"1","fill-opacity":"1","stroke-miterlimit":"4","font-size":"16","font-weight":"400","text-anchor":"start",opacity:1};
  function matrizen(t){
    let rest=t.replace(/([a-zA-Z]+)\s*\(([^)]*)\)/g,(_,n,a)=>{const v=zahlen(a);let m;
      if(n==="translate")m=[[1,0,0,1,v[0],v[1]||0]];
      else if(n==="scale")m=[[v[0],0,0,v[1]??v[0],0,0]];
      else if(n==="matrix"&&v.length===6)m=[v];
      else if(n==="rotate"){const w=v[0]*Math.PI/180,c=Math.cos(w),s=Math.sin(w),x=v[1]||0,y=v[2]||0;m=[[c,s,-s,c,x-c*x+s*y,y-s*x-c*y]]}
      else throw new Error("transform "+n);
      m.forEach(q=>out.push(q.map((e,i)=>i<4?String(+e.toFixed(6)):z(e)).join(" ")+" cm"));return ""});
    if(rest.replace(/[\s,]/g,""))throw new Error("transform "+t)}
  const K=.5522847498;
  function rechteck(x,y,w,h,rx,ry){
    rx=Math.min(rx,w/2);ry=Math.min(ry,h/2);if(!(rx>0&&ry>0))return `${z(x)} ${z(y)} ${z(w)} ${z(h)} re`;
    const a=rx*(1-K),b=ry*(1-K),r=x+w,u=y+h,c=(...v)=>v.map(z).join(" ")+" c";
    return [`${z(x+rx)} ${z(y)} m`,`${z(r-rx)} ${z(y)} l`,c(r-a,y,r,y+b,r,y+ry),`${z(r)} ${z(u-ry)} l`,c(r,u-b,r-a,u,r-rx,u),
      `${z(x+rx)} ${z(u)} l`,c(x+a,u,x,u-b,x,u-ry),`${z(x)} ${z(y+ry)} l`,c(x,y+b,x+a,y,x+rx,y),"h"].join("\n")}
  function pfad(d){
    const tok=d.match(/[a-zA-Z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/gi)||[],r=[];let i=0,b="",x=0,y=0,sx=0,sy=0;
    const n=()=>{const t=tok[i++];if(t===undefined||isNaN(t))throw new Error("Pfad "+d.slice(0,40));return +t};
    while(i<tok.length){
      if(/^[a-z]$/i.test(tok[i]))b=tok[i++];else if(!b||/z/i.test(b))throw new Error("Pfad "+d.slice(0,40));
      const rel=b!==b.toUpperCase(),ox=rel?x:0,oy=rel?y:0;
      switch(b.toUpperCase()){
        case "M":x=sx=ox+n();y=sy=oy+n();r.push(`${z(x)} ${z(y)} m`);b=rel?"l":"L";break;
        case "L":x=ox+n();y=oy+n();r.push(`${z(x)} ${z(y)} l`);break;
        case "H":x=ox+n();r.push(`${z(x)} ${z(y)} l`);break;
        case "V":y=oy+n();r.push(`${z(x)} ${z(y)} l`);break;
        case "Q":{const qx=ox+n(),qy=oy+n(),ex=ox+n(),ey=oy+n();
          r.push([x+2*(qx-x)/3,y+2*(qy-y)/3,ex+2*(qx-ex)/3,ey+2*(qy-ey)/3,ex,ey].map(z).join(" ")+" c");x=ex;y=ey;break}
        case "C":{const v=[ox+n(),oy+n(),ox+n(),oy+n(),ox+n(),oy+n()];r.push(v.map(z).join(" ")+" c");x=v[4];y=v[5];break}
        case "Z":r.push("h");x=sx;y=sy;break;
        default:throw new Error("Pfadbefehl "+b)}}
    return r.join("\n")}
  function gs(a,f){const k=z(a)+"/"+z(f);if(!deck.has(k))deck.set(k,{n:"G"+deck.size,a,f});out.push("/"+deck.get(k).n+" gs")}
  function gehe(el,eltern){
    const n=el.nodeName;if(["title","desc","metadata","style","defs"].includes(n))return;
    if(el.getAttribute("style")||el.getAttribute("clip-path")||el.getAttribute("mask"))throw new Error("style/clip/mask an "+n);
    if(el.getAttribute("display")==="none"||el.getAttribute("visibility")==="hidden")return;
    const st={...eltern};for(const a of ERBE){const v=el.getAttribute(a);if(v!==null&&v!=="inherit")st[a]=v}
    if(el.hasAttribute("opacity"))st.opacity=eltern.opacity*+el.getAttribute("opacity");
    const A=(a,v=0)=>{const t=el.getAttribute(a);if(t===null)return v;if(t.endsWith("%"))return parseFloat(t)/100*(/^(x|width)$/.test(a)?W:H);return parseFloat(t)};
    const t=el.getAttribute("transform");out.push("q");if(t)matrizen(t);
    if(n==="svg"||n==="g"||n==="a"){if(n==="svg"&&el!==wurzel)throw new Error("svg im svg");for(const k of el.children)gehe(k,st);out.push("Q");return}
    const fo=+st["fill-opacity"]*st.opacity,so=+st["stroke-opacity"]*st.opacity,sw=parseFloat(st["stroke-width"]);
    const fu=st.fill!=="none"&&fo>0&&n!=="line",li=st.stroke!=="none"&&so>0&&sw>0;
    if(!fu&&!li){out.pop();if(t)out.length=out.lastIndexOf("q");return}
    let p="";
    if(n==="text"){
      if(li)throw new Error("Text mit Kontur");
      const g=(+st["font-weight"]||(st["font-weight"]==="bold"?700:400))>=600?"600":"400",F=SCHRIFT[g],gr=parseFloat(st["font-size"]);
      const s=el.textContent.replace(/\s+/g," ").trim();let b=0,hex="";
      for(const c of s){const q=F.zeichen[c];if(!q)throw new Error("Zeichen «"+c+"» fehlt in der Schrift");b+=q[1];hex+=q[0].toString(16).padStart(4,"0");benutzt[g].set(q[0],[c,q[1]])}
      const v=st["text-anchor"]==="middle"?.5:st["text-anchor"]==="end"?1:0;
      if(fo<1)gs(1,fo);
      if(s)out.push(farbe(st.fill)+" rg",`BT /F${g} ${z(gr)} Tf 1 0 0 -1 ${z(A("x")-v*b*gr/1000)} ${z(A("y"))} Tm <${hex}> Tj ET`);
      out.push("Q");return}
    if(n==="rect"){const w=A("width"),h=A("height"),rx=el.getAttribute("rx"),ry=el.getAttribute("ry");
      if(w>0&&h>0)p=rechteck(A("x",0),A("y",0),w,h,+(rx??ry??0),+(ry??rx??0))}
    else if(n==="circle"||n==="ellipse"){const rx=n==="circle"?A("r"):A("rx",A("ry")),ry=n==="circle"?rx:A("ry",rx);if(rx>0&&ry>0)p=rechteck(A("cx")-rx,A("cy")-ry,2*rx,2*ry,rx,ry)}
    else if(n==="line")p=`${z(A("x1"))} ${z(A("y1"))} m\n${z(A("x2"))} ${z(A("y2"))} l`;
    else if(n==="polyline"||n==="polygon"){const v=zahlen(el.getAttribute("points")),r=[];for(let i=0;i+1<v.length;i+=2)r.push(`${z(v[i])} ${z(v[i+1])} ${i?"l":"m"}`);if(n==="polygon"&&r.length)r.push("h");p=r.join("\n")}
    else if(n==="path")p=pfad(el.getAttribute("d")||"");
    else throw new Error("Element "+n);
    if(p){
      if(fo<1||so<1)gs(so,fo);
      if(fu)out.push(farbe(st.fill)+" rg");
      if(li){out.push(farbe(st.stroke)+" RG",z(sw)+" w",({butt:0,round:1,square:2})[st["stroke-linecap"]]+" J",({miter:0,round:1,bevel:2})[st["stroke-linejoin"]]+" j",z(+st["stroke-miterlimit"])+" M");
        const d=zahlen(st["stroke-dasharray"]);if(d.length)out.push("["+d.map(z).join(" ")+"] 0 d")}
      out.push(p,fu&&li?(el.getAttribute("fill-rule")==="evenodd"?"B*":"B"):fu?(el.getAttribute("fill-rule")==="evenodd"?"f*":"f"):"S")}
    out.push("Q")}
  out.push(`${S.toFixed(8)} 0 0 ${(-S).toFixed(8)} ${z(-X*S)} ${z((Y+H)*S)} cm`);
  gehe(wurzel,START);

  /* Datei zusammensetzen: Objekte als Bytes, Ströme gepackt, wo der Browser es kann */
  const enc=new TextEncoder(),teile=[],ort=[];let lang=0;
  const roh=b=>{if(typeof b==="string")b=enc.encode(b);teile.push(b);lang+=b.length};
  const obj=(nr,s)=>{ort[nr]=lang;roh(`${nr} 0 obj\n${s}\nendobj\n`)};
  const strom=async(nr,daten,zus="")=>{
    let b=typeof daten==="string"?enc.encode(daten):daten,f="";
    if(typeof CompressionStream!=="undefined"){b=new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new CompressionStream("deflate"))).arrayBuffer());f=" /Filter /FlateDecode"}
    ort[nr]=lang;roh(`${nr} 0 obj\n<< /Length ${b.length}${f}${zus} >>\nstream\n`);roh(b);roh("\nendstream\nendobj\n")};
  const u16=s=>{let h="";for(let i=0;i<s.length;i++)h+=s.charCodeAt(i).toString(16).padStart(4,"0");return h};
  roh("%PDF-1.7\n");roh(new Uint8Array([37,226,227,207,211,10]));
  let nr=5;const fonts=[];
  for(const g of ["400","600"]){
    if(!benutzt[g].size)continue;
    const F=SCHRIFT[g],a=nr;nr+=5;const nm="SPURPL+"+F.name,gl=[...benutzt[g]].sort((p,q)=>p[0]-q[0]);
    fonts.push(`/F${g} ${a} 0 R`);
    obj(a,`<< /Type /Font /Subtype /Type0 /BaseFont /${nm} /Encoding /Identity-H /DescendantFonts [${a+1} 0 R] /ToUnicode ${a+4} 0 R >>`);
    obj(a+1,`<< /Type /Font /Subtype /CIDFontType2 /BaseFont /${nm} /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /FontDescriptor ${a+2} 0 R /CIDToGIDMap /Identity /DW 500 /W [${gl.map(([i,[,w]])=>`${i} [${w}]`).join(" ")}] >>`);
    obj(a+2,`<< /Type /FontDescriptor /FontName /${nm} /Flags 32 /FontBBox [${F.bbox.join(" ")}] /ItalicAngle 0 /Ascent ${F.auf} /Descent ${F.ab} /CapHeight 689 /StemV ${g==="600"?120:80} /FontFile2 ${a+3} 0 R >>`);
    const ttf=Uint8Array.from(atob(F.ttf),c=>c.charCodeAt(0));await strom(a+3,ttf,` /Length1 ${ttf.length}`);
    let cm="/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n1 begincodespacerange\n<0000> <ffff>\nendcodespacerange\n";
    for(let i=0;i<gl.length;i+=100){const t=gl.slice(i,i+100);cm+=`${t.length} beginbfchar\n${t.map(([k,[c]])=>`<${k.toString(16).padStart(4,"0")}> <${u16(c)}>`).join("\n")}\nendbfchar\n`}
    await strom(a+4,cm+"endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n")}
  await strom(4,out.join("\n"));
  obj(1,"<< /Type /Catalog /Pages 2 0 R /PageLayout /SinglePage /OpenAction [3 0 R /Fit] /ViewerPreferences << /DisplayDocTitle true >> >>");
  obj(2,"<< /Type /Pages /Kids [3 0 R] /Count 1 >>");
  obj(3,`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${z(W*S)} ${z(H*S)}] /Contents 4 0 R /Resources << /Font << ${fonts.join(" ")} >> /ExtGState << ${[...deck.values()].map(d=>`/${d.n} << /CA ${z(d.a)} /ca ${z(d.f)} >>`).join(" ")} >> >> >>`);
  obj(nr,`<< /Title <feff${u16(titel)}> >>`);
  const xr=lang;let x=`xref\n0 ${nr+1}\n0000000000 65535 f \n`;for(let i=1;i<=nr;i++)x+=String(ort[i]).padStart(10,"0")+" 00000 n \n";
  roh(x+`trailer\n<< /Size ${nr+1} /Root 1 0 R /Info ${nr} 0 R >>\nstartxref\n${xr}\n%%EOF\n`);
  return new Blob(teile,{type:"application/pdf"});
}
