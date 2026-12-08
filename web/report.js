let reportMonth = new Date().toLocaleDateString("sv-SE").slice(0,7);
let historyType = "all";
function monthReport(){
  const totals={in:0,out:0};
  const categorySpend={};
  for(const entry of S.tx){
    if(entry.date.slice(0,7)===reportMonth) {totals[entry.type]+=entry.amt;if(entry.type==="out"){const c=entry.category||"Boshqa";categorySpend[c]=(categorySpend[c]||0)+entry.amt}}
  }
  const sum=totals.in+totals.out;
  const stat=(title,value,style)=>'<div class="stat"><span class="sub">'+title+'</span><strong class="'+style+'">'+fmt(value)+' so‘m</strong></div>';
  const budgets=(S.budgets||[]).map(b=>{const spent=categorySpend[b.category]||0,pct=Math.min(100,Math.round(100*spent/b.amount));return '<div class="budgetline"><div><b>'+esc(b.category)+'</b><span class="sub">'+fmt(spent)+' / '+fmt(b.amount)+' so‘m</span></div><div class="bar"><i style="width:'+pct+'%;background:'+(spent>b.amount?'var(--r)':'var(--g)')+'"></i></div></div>'}).join("");
  const budgetControl=typeof SB!=="undefined"&&SB?'<button class="btn s" data-budget-add style="margin-top:12px">+ Limit qo‘shish</button>':'<div class="sub">Limit qo‘shish uchun ilovani Telegram orqali oching.</div>';
  return '<section class="report"><header><h2>Oy hisoboti</h2><input class="period" style="width:auto" id="month" aria-label="Hisobot oyi" type="month" value="'+reportMonth+'"></header><div class="row">'+stat("Kirim",totals.in,"in")+stat("Chiqim",totals.out,"out")+'</div><div class="bar" aria-hidden="true"><i style="width:'+(sum?100*totals.in/sum:0)+'%"></i><i style="width:'+(sum?100*totals.out/sum:0)+'%"></i></div><div class="sub">'+(sum?'Oy bo‘yicha farq · '+fmt(totals.in-totals.out)+' so‘m':'Bu oy uchun kirim yoki chiqim kiritilmagan.')+'</div><h2 style="margin-top:16px">Xarajat limitlari</h2>'+(budgets||'<div class="sub">Toifa bo‘yicha oylik limit belgilanmagan.</div>')+budgetControl+'</section>';
}
document.addEventListener("change",function(event){
  if(event.target.id==="month" && /^\d{4}-\d{2}$/.test(event.target.value)) {reportMonth=event.target.value;load().then(render)}
  if(event.target.id==="historyType"){historyType=event.target.value;render()}
});
