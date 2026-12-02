let reportMonth = new Date().toLocaleDateString("sv-SE").slice(0,7);
let historyType = "all";
function monthReport(){
  const totals={in:0,out:0};
  for(const entry of S.tx){
    if(entry.date.slice(0,7)===reportMonth) totals[entry.type]+=entry.amt;
  }
  const sum=totals.in+totals.out;
  const stat=(title,value,style)=>'<div class="stat"><span class="sub">'+title+'</span><strong class="'+style+'">'+fmt(value)+' so‘m</strong></div>';
  return '<section class="report"><header><h2>Oy hisoboti</h2><input class="period" style="width:auto" id="month" aria-label="Hisobot oyi" type="month" value="'+reportMonth+'"></header><div class="row">'+stat("Kirim",totals.in,"in")+stat("Chiqim",totals.out,"out")+'</div><div class="bar" aria-hidden="true"><i style="width:'+(sum?100*totals.in/sum:0)+'%"></i><i style="width:'+(sum?100*totals.out/sum:0)+'%"></i></div><div class="sub">'+(sum?'Oy bo‘yicha farq · '+fmt(totals.in-totals.out)+' so‘m':'Bu oy uchun kirim yoki chiqim kiritilmagan.')+'</div></section>';
}
document.addEventListener("change",function(event){
  if(event.target.id==="month" && /^\d{4}-\d{2}$/.test(event.target.value)) {reportMonth=event.target.value;render()}
  if(event.target.id==="historyType"){historyType=event.target.value;render()}
});
