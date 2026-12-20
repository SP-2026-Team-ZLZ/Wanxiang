import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');
const RUNTIME = process.env.CODEX_RUNTIME_ROOT ?? 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1218-836-0_26.1218.836.0_x64__3k8sg7r9htsxt/dependencies';
process.env.RUNTIME_NODE_MODULES ??= path.join(RUNTIME,'node/node_modules');
const SKILL = process.env.CODEX_PRESENTATIONS_SKILL ?? 'C:/Users/Lenovo/.codex/plugins/cache/openai-primary-runtime/presentations/26.1218.11356/skills/presentations';
const { Presentation, PresentationFile, FileBlob } = await import(pathToFileURL(path.join(RUNTIME,'node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const { makeSpeakerNotesParagraphs, applyPresentationChartFont, finalizePresentation } = await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')).href);
const { defineLayoutSlot, fillLayoutSlot, addSlideNumber } = await import(pathToFileURL(path.join(SKILL,'container_tools/native_layout_slots.mjs')).href);
const D = JSON.parse(await fs.readFile(path.join(HERE,'deck_data.json'),'utf8'));
const N = JSON.parse((await fs.readFile(path.join(HERE,'speaker_notes.json'),'utf8')).replace(/^\uFEFF/,''));
const TMP = path.join(HERE,'.build');
const OUT = path.join(HERE,'output');
await fs.mkdir(TMP,{recursive:true}); await fs.mkdir(OUT,{recursive:true});
const FINAL = path.join(OUT,process.env.DECK_FILENAME ?? '次日光伏功率预测_7分钟汇报.pptx');
const P = Presentation.create({slideSize:{width:1280,height:720}});
const FONT = 'Microsoft YaHei';
P.theme.defaultFont=FONT;
const C = {ink:'#19364C', muted:'#597184', blue:'#416AAD',green:'#008171',orange:'#CE572B', light:'#EFF4F7',grid:'#DCE5EB',white:'#FFFFFF'};
const NONE = {style:'solid',fill:'none',width:0};
const fontPolicy = {basis:'design',families:[FONT]};
const master = P.masters.add('学术汇报正文');
const layout = P.layouts.add('正文标题与来源'); layout.setParentLayoutId(master.id);
const slots = {
 title:defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:64,top:42,width:1152,height:66},style:{typeface:FONT,fontSize:'32pt',bold:true,color:C.ink,insets:0}}),
 sub:defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:66,top:118,width:1148,height:54},style:{typeface:FONT,fontSize:'17pt',color:C.muted,insets:0}}),
 source:defineLayoutSlot(layout,{name:'Source',type:'footer',index:2,position:{left:66,top:676,width:1080,height:24},style:{typeface:FONT,fontSize:'9pt',italic:true,color:C.muted,insets:0}}),
};
addSlideNumber(master,{position:{left:1170,top:676,width:44,height:24},style:{typeface:FONT,fontSize:'10pt',color:C.muted,alignment:'right',insets:0}});
function text(slide,name,value,x,y,w,h,pt=17,color=C.ink,bold=false){
 const sh=slide.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:NONE});
 sh.text=value;sh.text.style={typeface:FONT,fontSize:`${pt}pt`,color,bold,insets:0,verticalAlignment:'top'};return sh;
}
function rect(slide,name,x,y,w,h,fill){return slide.shapes.add({name,geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:NONE});}
function panel(slide,label,x,y,w){text(slide,'Panel heading',label,x,y,w,36,19,C.ink,true);rect(slide,'Exhibit rule',x,y+39,w,1,C.grid);}
function body(i,subtitle,source){
 const s=P.slides.add({layoutId:layout.id});s.background.fill=C.white;
 fillLayoutSlot(s,slots.title,N[i-1].title);fillLayoutSlot(s,slots.sub,subtitle);fillLayoutSlot(s,slots.source,source);
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[`建议 ${N[i-1].seconds} 秒。${N[i-1].speech}`],sources:N[i-1].sources});return s;
}
let sourceList=[];
function chart(slide,type,box,categories,series,{max,min=0,labels=false,unit='',legend=true,xVisible=true,labelFormat='0.000',source=''}={}){
 const ch=slide.charts.add(type,{position:box,categories,series,
  hasLegend:legend,legend:{position:'bottom',overlay:false,textStyle:{typeface:FONT,fontSize:'12pt',fill:C.ink}},
  barOptions:{direction:'column',grouping:'clustered',gapWidth:70},
  xAxis:{visible:xVisible,textStyle:{typeface:FONT,fontSize:'12pt',fill:C.ink},line:{style:'solid',fill:C.grid,width:1},majorGridlines:null},
  yAxis:{min,...(max===undefined?{}:{max}),title:unit?{text:unit,textStyle:{typeface:FONT,fontSize:'12pt',fill:C.muted}}:undefined,
   numberFormatCode:'0.0',textStyle:{typeface:FONT,fontSize:'12pt',fill:C.muted},majorGridlines:{style:'solid',fill:C.grid,width:1},line:NONE},
  dataLabels:{showValue:labels,position:'outEnd',numberFormatCode:labelFormat,textStyle:{typeface:FONT,fontSize:'12pt',fill:C.ink}},
  chartFill:C.white,plotAreaFill:C.white,chartLine:NONE,plotAreaLine:NONE});
 applyPresentationChartFont(ch,{fontFamily:FONT});sourceList.push(source);return ch;
}
function lineSeries(name,values,color){return {name,values,line:{style:'solid',fill:color,width:2.3},marker:{symbol:'none'}};}
function table(slide,values,x,y,width,height,widths){
 const t=slide.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width,height,columnWidths:widths,values});
 t.borders.assign({style:'solid',fill:C.white,width:1});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
  const cell=t.getCell(r,c);cell.fill=r===0?C.ink:(r%2?C.light:C.white);
  cell.text.style={typeface:FONT,fontSize:'15pt',bold:r===0,color:r===0?C.white:C.ink,alignment:c?'right':'left',verticalAlignment:'middle',insets:10};
 }return t;
}
function metric(slide,value,label,x,y,w=300,color=C.green){text(slide,'Metric',value,x,y,w,70,36,color,true);text(slide,'Metric description',label,x,y+78,w,80,17,C.ink);}

// A plain cover suits the classroom research setting.
{
 const s=P.slides.add();s.background.fill=C.ink;
 text(s,'Cover context','随机过程期末作业',72,76,1000,44,20,'#B8D9DB');
 text(s,'Title',N[0].title,72,222,1120,90,48,C.white,true);
 text(s,'Subtitle','工作流复现、历史修正与误差分析',76,340,1100,62,25,'#D6E4EB');
 text(s,'Authors','李家良　张景实　张栩涛',76,518,1000,42,18,C.white);
 const dt=text(s,'Cover date','2026 年 12 月',76,574,1000,36,15,'#B8D9DB');dt.text.italic=true;
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[`建议 15 秒。${N[0].speech}`],sources:N[0].sources});
}
{
 const s=body(2,'每次预测未来 96 个 15 分钟点，严格区分预测前可用信息与事后解释','来源　小组工作流复现记录、课程学生包评测说明');
 panel(s,'第一、二题　单站工作流复现',66,206,536);
 panel(s,'第三题　三站自主算法',674,206,538);
 text(s,'Task12 data','PVOD station00\n2018—2019 年连续时序\n32 个完整测试窗，每窗 96 点',66,278,530,145,21);
 text(s,'Task12 measure','MAE、RMSE\n沿用原始 power 标度',66,480,530,90,23,C.blue,true);
 text(s,'Task3 data','A / B / C 容量分别为 8 / 15 / 25 MW\n本站七日历史与次日气象预报\n4 个公开验证日，共 12 个场站日',674,278,538,145,21);
 text(s,'Task3 measure','nMAE（%）\n先按容量归一化，再对三站等权平均',674,480,538,100,21,C.green,true);
}
{
 const s=body(3,'训练期内部搜索，验证期选模，测试期冻结参数并滚动更新历史','来源　小组第一题逐点预测、测试得分与时间边界核验');
 const w=D.task1_window;
 panel(s,'首个完整测试窗的功率对比',66,205,760);
 chart(s,'line',{left:66,top:253,width:760,height:340},w.ds,[lineSeries('实测',w.y,C.ink),lineSeries('SeasonalNaive',w.SeasonalNaive,C.orange),lineSeries('AutoRidge',w.AutoRidge,C.green)],{xVisible:false,unit:'原始 power 标度',source:'coursework/figures/task1/task1_window.csv, ds/y/SeasonalNaive/AutoRidge; 96 points, original power scale'});
 text(s,'Window time','2019-05-11 17时45分至 05-12 17时30分，按目标时间顺序绘制',83,610,775,36,12.5,C.muted);
 metric(s,'0.3504','AutoRidge 全测试期 MAE',886,260,325);
 metric(s,'0.3727','SeasonalNaive 全测试期 MAE',886,444,325,C.orange);
}
{
 const s=body(4,'高波动组 20 窗，低波动组 12 窗，每模型每窗均为 96 点','来源　小组第二题场景规则与四模型统一测试结果');
 const names=['SeasonalNaive','AutoRidge','AutoLinearRegression'];
 chart(s,'bar',{left:66,top:212,width:1146,height:355},['低波动','高波动'],names.map((m,i)=>({name:m,values:['low_variation','high_variation'].map(scene=>D.scenes.find(r=>r.model===m&&r.scene===scene).mae),fill:[C.orange,C.green,C.blue][i]})),{labels:true,max:.55,unit:'MAE（原始 power 标度）',source:'coursework/task2/results/scene_scores.csv, scene/model/mae; 12 low-variation and 20 high-variation windows'});
 text(s,'Lasso note','AutoLasso 与 SeasonalNaive 的输出重合，完整比较保留四组',86,584,1120,35,17,C.ink);
 text(s,'Scene limitation','波动阈值来自训练期，当窗实测标签仅用于事后解释',86,625,1120,31,15,C.muted);
}
{
 const s=body(5,'按固定 AutoRidge 的测试窗口 MAE 降序，选取前两名进行事后解释','来源　小组第二题逐窗误差、原始功率及辐照度关联诊断');
 const cols=[66,672];
 D.error_curves.forEach((w,j)=>{
  const e=D.error_cases.find(r=>r.window_id===w.window_id);const x=cols[j];
  panel(s,j===0?'窗口 28　低波动，主要低估':'窗口 24　高波动，主要高估',x,204,540);
  chart(s,'line',{left:x,top:252,width:540,height:280},w.time,[lineSeries('实测',w.truth,C.ink),lineSeries('前日同期',w.SeasonalNaive,C.orange),lineSeries('AutoRidge',w.AutoRidge,C.green)],{xVisible:false,unit:'原始 power 标度',source:`coursework/task2/results/scene_forecasts.csv, window_id=${w.window_id}; ds/y/y_pred; all 96 points`});
  text(s,'Error metric',`MAE ${e.mae.toFixed(4)}　Bias ${e.bias>=0?'+':''}${e.bias.toFixed(4)}`,x+15,549,520,38,20,C.ink,true);
  text(s,'Explanation',`前日平均功率 ${e.previous_power_mean.toFixed(3)}\n目标窗平均功率 ${e.current_power_mean.toFixed(3)}`,x+15,596,520,65,17,C.muted);
 });
}
{
 const s=body(6,'以天气持续性提出可检验假设，每站独立拟合并冻结系数','来源　小组第三题正式算法及研究设计');
 panel(s,'预测时可计算的历史差距',66,211,680);
 text(s,'Gap formula','z =（次日预报日均辐照度 − 昨日实测日均辐照度）/ 1000',66,278,1130,55,23,C.blue,true);
 text(s,'Forecast formula','功率比例预测 = x ×（β₁ + β₂ z）',66,382,1080,65,32,C.green,true);
 text(s,'Input definition','x 为每个 15 分钟点的预报辐照度 / 1000',68,473,1000,40,21);
 text(s,'Method detail','无截距岭回归，惩罚系数为 1\n输出限制在 0 与装机容量之间',68,544,550,80,19,C.muted);
 text(s,'Method boundary','同一日共用一个幅度系数\n日内形状沿用气象预报曲线',711,544,500,80,19,C.muted);
}
{
 const s=body(7,'三站等权平均 nMAE，相同的 12 个公开验证场站日','来源　小组第三题六组同样本消融预测与分站误差核验');
 const methods=[['学生包原版','original'],['无历史，同训练日期','no_history'],['仅增加预报交互项','forecast_only'],['第一版单日修正','full']];
 chart(s,'bar',{left:66,top:219,width:1146,height:375},methods.map(r=>r[0]),[{name:'nMAE（%）',values:methods.map(([,k])=>D.sites.reduce((a,r)=>a+r[k],0)/3),fill:C.green}],{legend:false,labels:true,max:2.5,unit:'nMAE（%）',labelFormat:'0.0000',source:'coursework/task3/results/site_error_scores.csv; unweighted mean across A/B/C; percent units'});
 text(s,'Ablation takeaway','第一版相对原版下降约 7.11%，绝对下降约 0.1307 个百分点',98,612,1110,38,21,C.ink,true);
}
{
 const s=body(8,'容量归一化后比较，平均收益仍集中于部分场站和日期','来源　小组第三题分站结果与 12 个场站日误差明细');
 chart(s,'bar',{left:66,top:222,width:760,height:385},D.sites.map(r=>`${r.site} 站`),[{name:'学生包原版',values:D.sites.map(r=>r.original),fill:C.orange},{name:'第一版',values:D.sites.map(r=>r.full),fill:C.green}],{labels:true,max:2.5,unit:'nMAE（%）',source:'coursework/task3/results/site_error_scores.csv, site/original/full; nMAE in percent units'});
 metric(s,'72.95%','B 站占三站百分点降幅之和',886,262,325);
 metric(s,'7 / 12','第一版优于原版的场站日数',886,443,325,C.blue);
 text(s,'Capacity detail','A 站 8 MW，B 站 15 MW，C 站 25 MW；每站各 4 个验证日',84,622,1090,32,15,C.muted);
}
{
 const s=body(9,'C 站 2025 年 12 月 15 日，原版 nMAE 1.0243%，第一版 1.4545%','来源　小组第三题 C02 逐点预测、天气与拟合系数核对');
 chart(s,'line',{left:66,top:224,width:747,height:370},D.failure.time,[lineSeries('实测',D.failure.power_mw,C.ink),lineSeries('学生包原版',D.failure.original,C.orange),lineSeries('第一版',D.failure.full,C.green)],{xVisible:false,unit:'功率（MW）',source:'coursework/task3/results/ablation_predictions.csv, case_id C02, time/power_mw/original/full; 96 points, MW'});
 text(s,'Failure chart range','00时00分至 23时45分，96 个连续目标点',96,609,725,35,14,C.muted);
 panel(s,'日均辐照度（W/m²）',870,223,342);
 table(s,[['信息','数值'],['次日预报','139.96'],['昨日实测','141.06'],['当日实测','113.58']],870,277,342,204,[206,136]);
 text(s,'Failure explanation','历史差距接近零\n当日实测明显下降\n较高基础系数加重高估',876,517,336,110,20,C.ink,true);
}
{
 const s=body(10,'864 个不同场站日，更换训练长度与起报偏移，历史区间存在重叠','来源　小组第三题跨时段验证，本次重新计算汇总');
 panel(s,'跨时段平均 nMAE（%）',66,213,590);
 chart(s,'bar',{left:66,top:265,width:590,height:325},['原版','第一版','第二版'],[{name:'nMAE（%）',values:['original','first','refined'].map(k=>D.generalization.mean[k]),fill:C.blue}],{labels:true,legend:false,max:4,unit:'nMAE（%）',labelFormat:'0.0000',source:'coursework/task3/experiments/generalization.py evaluate; all 864 site-days; average original/first/refined nMAE in percent units'});
 panel(s,'实测辐照变化较大的 267 个场站日',723,213,489);
 table(s,[['模型','nMAE'],['原版',`${D.generalization.by_large.True.original.toFixed(4)}%`],['第一版',`${D.generalization.by_large.True.first.toFixed(4)}%`]],723,284,489,179,[280,209]);
 text(s,'Generalization caveat','大幅变化时，第一版误差高于原版\n该分组依赖实测，仅用于事后分析',726,507,486,110,19,C.ink);
 text(s,'Generalization takeaway','第二版在 12 月公开验证更优，跨时段优势未稳定延续',86,626,1120,34,17,C.muted);
}
{
 const s=body(11,'正式接口保留第一版单日修正，七日修正与动态融合保留为对照','来源　小组工作流复现、误差分析与第三题综合结论');
 text(s,'Conclusion first','历史功率模型容易滞后于跨日幅度变化',70,230,1138,55,29,C.ink,true);
 text(s,'Conclusion evidence','第一版公开验证 nMAE 为 1.7077%，跨时段平均为 3.0465%',74,319,1138,55,24,C.green,true);
 rect(s,'Conclusion separator',74,420,1134,1,C.grid);
 text(s,'Conclusion boundary','失败案例提示天气持续性与日均修正的限制',74,457,1120,55,25,C.ink,true);
 text(s,'Conclusion limitations','公开数据参与过研究设计，各验证安排共享历史\n正式盲测由教师独立执行，后续需用独立数据检验',77,544,1120,84,21,C.muted);
}
if(P.slides.items.length!==11)throw new Error('Expected 11 authored slides');
const candidate=path.join(TMP,'candidate.pptx');
await (await PresentationFile.exportPptx(P)).save(candidate);
const runtimePython=path.join(RUNTIME,'python/python.exe');
const paths=spawnSync(runtimePython,['-c','import zipfile,json,sys; z=zipfile.ZipFile(sys.argv[1]); print(json.dumps([n for n in z.namelist() if "/charts/chart" in n and n.endswith(".xml")]))',candidate],{encoding:'utf8'});
if(paths.status!==0)throw new Error(paths.stderr);
const chartPaths=JSON.parse(paths.stdout);if(chartPaths.length!==sourceList.length)throw new Error('Chart-source mapping mismatch');
const chartSources=Object.fromEntries(chartPaths.map((p,i)=>[p,sourceList[i]]));
await fs.writeFile(path.join(TMP,'chart_sources.json'),JSON.stringify(chartSources,null,2));
const enrich=spawnSync(runtimePython,[path.join(HERE,'enrich_chart_sources.py'),candidate,path.join(TMP,'chart_sources.json')],{encoding:'utf8'});
if(enrich.status!==0)throw new Error(enrich.stderr);console.log(enrich.stdout);
const result=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,finalPath:FINAL,
 pythonExecutable:runtimePython,
 integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--require-native-table-slide','9','--require-native-table-slide','10'],
 requiredNativeChartOwnerSlides:[3,4,5,7,8,9,10],requiredNativeTableOwnerSlides:[9,10],
 fontPolicy,verifyArtifactToolImport:true,
 receiptPath:path.join(TMP,path.basename(FINAL)+'.validation.json')});
console.log('FINALIZED',result.finalPath,'SHA256',result.finalSha256);
// Render the saved final deck after reopening it, including every final slide.
const finalDeck=await PresentationFile.importPptx(await FileBlob.load(FINAL));
for(const [i,s] of finalDeck.slides.items.entries()){
 const png=await finalDeck.export({slide:s,format:'png',scale:1});
 await fs.writeFile(path.join(TMP,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
console.log('RENDERED',finalDeck.slides.items.length,'slides');
