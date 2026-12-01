// Convierte bloques.json en el informe Word. Uso: node render.js bloques.json salida.docx
const fs = require("fs");
const path = require("path");
const d = require("docx");
const {Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, AlignmentType,
  HeadingLevel, ExternalHyperlink, TableOfContents, SimpleField, PageBreak, Header, PageNumber, LevelFormat, TabStopType, VerticalAlign, LineRuleType} = d;

const [, , entrada, salida] = process.argv;
const BL = JSON.parse(fs.readFileSync(entrada, "utf8"));
const RAIZ = path.resolve(__dirname, "..", "..");
const C = {vino: "7A1F3D", rosa: "B04A6E", marino: "1F2A44", oro: "C9A96E", gris: "6B6066", fondo: "FBF5F7", codigo: "F6F1F3", borde: "E7D6DD"};
const CUERPO = "Calibri", TIT = "Georgia", MONO = "Consolas";
const ANCHO = 9026; // A4 con margenes de 2.54 cm, en DXA

// texto con **negrita**, *cursiva* y `codigo`
function runs(t, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|https?:\/\/[^\s)]+)/g;
  let i = 0, m;
  while ((m = re.exec(t))) {
    if (m.index > i) out.push(new TextRun({text: t.slice(i, m.index), ...base}));
    const s = m[0];
    if (s.startsWith("**")) out.push(new TextRun({text: s.slice(2, -2), bold: true, ...base}));
    else if (s.startsWith("http")) out.push(new ExternalHyperlink({link: s, children: [new TextRun({text: s, color: "1F5FA8", underline: {}, ...base})]}));
    else if (s.startsWith("`")) out.push(new TextRun({text: s.slice(1, -1), font: MONO, size: 19, color: C.vino, ...base}));
    else out.push(new TextRun({text: s.slice(1, -1), italics: true, ...base}));
    i = m.index + s.length;
  }
  if (i < t.length) out.push(new TextRun({text: t.slice(i), ...base}));
  return out;
}

function caption(label, n, titulo) {
  return new Paragraph({
    style: "Caption", keepNext: true, keepLines: true, spacing: {before: 200, after: 80, line: 276, lineRule: LineRuleType.AUTO},
    children: [new TextRun({text: label + " ", bold: true, color: C.vino}), new SimpleField(`SEQ ${label} \\* ARABIC`, String(n)),
      new TextRun({break: 1}), new TextRun({text: titulo, italics: true})],
  });
}
function nota(t) {
  return new Paragraph({spacing: {before: 80, after: 240, line: 276, lineRule: LineRuleType.AUTO}, alignment: AlignmentType.JUSTIFIED,
    children: [new TextRun({text: "Nota. ", italics: true, size: 19, color: C.gris}), ...runs(t, {size: 19, color: "3A3036"})]});
}

const hijos = [];
let listaN = 0;
const portada = [];
for (const b of BL) {
  if (b.t === "portada") {
    const logo = fs.readFileSync(b.logo);
    portada.push(new Paragraph({alignment: AlignmentType.CENTER, spacing: {before: 0, after: 160, line: 240, lineRule: LineRuleType.AUTO}, children: [new ImageRun({type: "png", data: logo, transformation: {width: 118, height: 219}})]}));
    const c = (t, o = {}) => new Paragraph({alignment: AlignmentType.CENTER, spacing: {before: o.antes || 0, after: o.despues || 40, line: o.linea || 276, lineRule: LineRuleType.AUTO},
      children: [new TextRun({text: t, font: o.fuente || CUERPO, size: o.tam || 22, bold: !!o.b, italics: !!o.i, color: o.color || "2A2228", allCaps: !!o.caps})]});
    portada.push(c("UNIVERSIDAD MAYOR DE SAN ANDRÉS", {fuente: TIT, tam: 28, b: 1, color: C.marino}));
    portada.push(c("FACULTAD DE CIENCIAS PURAS Y NATURALES", {tam: 20, color: C.gris}));
    portada.push(c("CARRERA DE INFORMÁTICA", {tam: 20, color: C.gris, despues: 360}));
    portada.push(c(b.tema, {tam: 22, caps: 1, color: C.oro, b: 1, despues: 120}));
    portada.push(c(b.titulo, {fuente: TIT, tam: 40, b: 1, color: C.vino, linea: 300, despues: 160}));
    portada.push(c(b.subtitulo, {tam: 22, i: 1, color: C.rosa, despues: 600, linea: 300}));
    for (const [k, v] of b.datos) {
      portada.push(new Paragraph({alignment: AlignmentType.CENTER, spacing: {after: 60}, children: [new TextRun({text: k + ": ", color: C.gris, size: 21}), new TextRun({text: v, bold: true, size: 22, color: "2A2228"})]}));
    }
    portada.push(c(b.pie, {antes: 700, tam: 20, color: C.gris}));
    continue;
  }
  if (b.t === "indices") {
    for (const [tit, label] of [["Índice general", null], ["Índice de figuras", "Figura"], ["Índice de tablas", "Tabla"]]) {
      hijos.push(new Paragraph({heading: HeadingLevel.TITLE, pageBreakBefore: true, children: [new TextRun(tit)]}));
      hijos.push(label ? new TableOfContents(tit, {hyperlink: true, captionLabelIncludingNumbers: label})
        : new TableOfContents(tit, {hyperlink: true, headingStyleRange: "1-3"}));
    }
    continue;
  }
  if (b.t === "h1") { hijos.push(new Paragraph({heading: HeadingLevel.HEADING_1, pageBreakBefore: b.salto !== false, children: [new TextRun(b.x)]})); continue; }
  if (b.t === "h2") { hijos.push(new Paragraph({heading: HeadingLevel.HEADING_2, children: [new TextRun(b.x)]})); continue; }
  if (b.t === "h3") { hijos.push(new Paragraph({heading: HeadingLevel.HEADING_3, children: [new TextRun(b.x)]})); continue; }
  if (b.t === "p") { hijos.push(new Paragraph({alignment: AlignmentType.JUSTIFIED, indent: b.sangria ? {firstLine: 567} : undefined, children: runs(b.x)})); continue; }
  if (b.t === "refs") {
    for (const r of b.items) hijos.push(new Paragraph({alignment: AlignmentType.LEFT, indent: {left: 720, hanging: 720}, spacing: {after: 120, line: 320, lineRule: LineRuleType.AUTO}, children: runs(r)}));
    continue;
  }
  if (b.t === "salto") { hijos.push(new Paragraph({children: [new PageBreak()]})); continue; }
  if (b.t === "destacado") {
    hijos.push(new Paragraph({alignment: AlignmentType.LEFT, spacing: {before: 160, after: 200, line: 300, lineRule: LineRuleType.AUTO}, indent: {left: 340, right: 340},
      shading: {type: ShadingType.CLEAR, fill: C.fondo, color: "auto"}, border: {left: {style: BorderStyle.SINGLE, size: 24, color: C.oro, space: 10}},
      children: runs(b.x, {italics: false, color: C.marino})}));
    continue;
  }
  if (b.t === "formula") {
    hijos.push(new Paragraph({alignment: AlignmentType.CENTER, spacing: {before: 120, after: b.nota ? 40 : 200}, keepNext: !!b.nota,
      children: [new TextRun({text: b.x, font: "Cambria Math", size: 24, color: C.marino})]}));
    if (b.nota) hijos.push(new Paragraph({alignment: AlignmentType.CENTER, spacing: {after: 200}, children: runs(b.nota, {size: 19, color: C.gris})}));
    continue;
  }
  if (b.t === "lista") {
    const inst = ++listaN;
    for (const it of b.items) hijos.push(new Paragraph({numbering: {reference: b.num ? "num" : "vineta", level: 0, instance: b.num ? inst : 0}, alignment: AlignmentType.JUSTIFIED,
      spacing: {after: 60}, children: runs(it)}));
    continue;
  }
  if (b.t === "fig") {
    hijos.push(caption("Figura", b.n, b.titulo));
    let w = b.ancho / 2.54 * 96, h = w * b.h / b.w;
    const hm = b.alto_max / 2.54 * 96;
    if (h > hm) { w = w * hm / h; h = hm; }
    const ext = b.ruta.toLowerCase().endsWith(".jpg") ? "jpg" : "png";
    hijos.push(new Paragraph({alignment: AlignmentType.CENTER, keepNext: !!b.nota, spacing: {before: 60, after: 60, line: 240, lineRule: LineRuleType.AUTO},
      children: [new ImageRun({type: ext, data: fs.readFileSync(b.ruta), transformation: {width: Math.round(w), height: Math.round(h)}})]}));
    if (b.nota) hijos.push(nota(b.nota));
    continue;
  }
  if (b.t === "tabla") {
    hijos.push(caption("Tabla", b.n, b.titulo));
    const nc = b.cols.length;
    let an = b.anchos ? b.anchos.map(x => Math.round(x / b.anchos.reduce((s, y) => s + y, 0) * ANCHO)) : Array(nc).fill(Math.floor(ANCHO / nc));
    an[nc - 1] += ANCHO - an.reduce((s, x) => s + x, 0);
    const tam = b.peq ? 16 : 18;
    const borde = {style: BorderStyle.SINGLE, size: 4, color: C.borde};
    const celda = (t, i, cab, par) => new TableCell({width: {size: an[i], type: WidthType.DXA}, verticalAlign: VerticalAlign.CENTER,
      shading: {type: ShadingType.CLEAR, color: "auto", fill: cab ? C.vino : par ? C.fondo : "FFFFFF"},
      margins: {top: 50, bottom: 50, left: 90, right: 90}, borders: {top: borde, bottom: borde, left: borde, right: borde},
      children: String(t).split("\n").map(l => new Paragraph({spacing: {before: 0, after: 0, line: 252, lineRule: LineRuleType.AUTO}, children: runs(l, cab ? {bold: true, color: "FFFFFF", size: tam} : {size: tam})}))});
    const filas = [new TableRow({tableHeader: true, cantSplit: true, children: b.cols.map((c, i) => celda(c, i, true))})]
      .concat(b.filas.map((f, k) => new TableRow({cantSplit: true, children: f.map((c, i) => celda(c, i, false, k % 2 === 1))})));
    hijos.push(new Table({width: {size: ANCHO, type: WidthType.DXA}, columnWidths: an, rows: filas}));
    hijos.push(b.nota ? nota(b.nota) : new Paragraph({spacing: {after: 200}, children: []}));
    continue;
  }
  if (b.t === "codigo") {
    if (b.titulo) hijos.push(new Paragraph({keepNext: true, spacing: {before: 160, after: 60}, children: [new TextRun({text: b.titulo, bold: true, color: C.marino, size: 20})]}));
    if (b.archivo) hijos.push(new Paragraph({keepNext: true, spacing: {before: 80, after: 0}, shading: {type: ShadingType.CLEAR, fill: C.vino, color: "auto"},
      children: [new TextRun({text: "  " + b.archivo + (b.desde > 1 ? `   ·   desde la línea ${b.desde}` : ""), font: MONO, size: 16, color: "FFFFFF", bold: true})]}));
    const ancho = String(b.desde + b.lineas.length).length;
    b.lineas.forEach((l, i) => {
      hijos.push(new Paragraph({spacing: {before: 0, after: 0, line: 228, lineRule: LineRuleType.AUTO}, shading: {type: ShadingType.CLEAR, fill: C.codigo, color: "auto"},
        border: {left: {style: BorderStyle.SINGLE, size: 18, color: C.rosa, space: 4}}, indent: {left: 120},
        keepLines: true, children: [new TextRun({text: String(b.desde + i).padStart(ancho, " ") + "  ", font: MONO, size: 14, color: "A8939C"}),
          new TextRun({text: l.replace(/\t/g, "    ") || " ", font: MONO, size: 15, color: "2B2228"})]}));
    });
    hijos.push(new Paragraph({spacing: {after: 160}, children: []}));
    continue;
  }
}

const encabezado = new Header({children: [new Paragraph({tabStops: [{type: TabStopType.RIGHT, position: ANCHO}],
  border: {bottom: {style: BorderStyle.SINGLE, size: 6, color: C.oro, space: 4}},
  children: [new TextRun({text: "BLOOM · APRENDIZAJE POR REFUERZO · DAT-255", size: 15, color: C.gris, characterSpacing: 20}),
    new TextRun({text: "\t", size: 16}), new TextRun({children: [PageNumber.CURRENT], size: 18, color: C.vino, bold: true})]})]});

const doc = new Document({
  creator: "Angela Luz Mamani Castro", title: "Bloom: un coach y planificador semanal con aprendizaje por refuerzo", description: "Informe del proyecto final de Machine Learning",
  features: {updateFields: true},
  styles: {
    default: {document: {run: {font: CUERPO, size: 22, color: "2A2228"}, paragraph: {spacing: {line: 360, lineRule: LineRuleType.AUTO, after: 120}}}},
    paragraphStyles: [
      {id: "Title", name: "Title", basedOn: "Normal", next: "Normal", run: {font: TIT, size: 34, bold: true, color: C.vino},
        paragraph: {spacing: {before: 0, after: 240}, border: {bottom: {style: BorderStyle.SINGLE, size: 12, color: C.oro, space: 6}}}},
      {id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: {font: TIT, size: 34, bold: true, color: C.vino},
        paragraph: {spacing: {before: 0, after: 280, line: 300, lineRule: LineRuleType.AUTO}, keepNext: true, outlineLevel: 0, border: {bottom: {style: BorderStyle.SINGLE, size: 12, color: C.oro, space: 6}}}},
      {id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: {font: TIT, size: 27, bold: true, color: C.rosa},
        paragraph: {spacing: {before: 360, after: 160, line: 300, lineRule: LineRuleType.AUTO}, keepNext: true, outlineLevel: 1}},
      {id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: {font: CUERPO, size: 24, bold: true, italics: true, color: C.marino},
        paragraph: {spacing: {before: 240, after: 120, line: 300, lineRule: LineRuleType.AUTO}, keepNext: true, outlineLevel: 2}},
      {id: "Caption", name: "caption", basedOn: "Normal", next: "Normal", run: {font: CUERPO, size: 21, color: "2A2228"}, paragraph: {spacing: {before: 200, after: 80}}},
    ],
  },
  numbering: {config: [
    {reference: "vineta", levels: [{level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: {paragraph: {indent: {left: 720, hanging: 300}}, run: {color: C.rosa}}}]},
    {reference: "num", levels: [{level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: {paragraph: {indent: {left: 720, hanging: 360}}, run: {color: C.vino, bold: true}}}]},
  ]},
  sections: [
    {properties: {page: {size: {width: 11906, height: 16838}, margin: {top: 1440, bottom: 1440, left: 1440, right: 1440}}}, children: portada},
    {properties: {page: {size: {width: 11906, height: 16838}, margin: {top: 1440, bottom: 1300, left: 1440, right: 1440}, pageNumbers: {start: 2}}}, headers: {default: encabezado}, children: hijos},
  ],
});
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(salida, buf); console.log("ok", salida, (buf.length / 1e6).toFixed(1), "MB"); });
