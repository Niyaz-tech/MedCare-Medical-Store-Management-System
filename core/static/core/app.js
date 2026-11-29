(function(){
 const items=document.getElementById('billItems');
 const add=document.getElementById('addItem');
 const total=document.getElementById('billTotal');
 if(!items||!add)return;
 function update(){let sum=0;items.querySelectorAll('.bill-item').forEach(row=>{const opt=row.querySelector('select').selectedOptions[0];const qty=parseInt(row.querySelector('.qty-input').value||'0',10);if(opt&&opt.dataset.price&&qty>0){const base=parseFloat(opt.dataset.price)*qty;sum+=base+base*parseFloat(opt.dataset.gst||'0')/100;}});total.textContent='₹'+sum.toFixed(2);}
 function bind(row){row.querySelectorAll('select,input').forEach(el=>el.addEventListener('change',update));row.querySelector('.remove-item').addEventListener('click',()=>{if(items.querySelectorAll('.bill-item').length>1)row.remove();else{row.querySelector('select').value='';row.querySelector('.qty-input').value=1;}update();});}
 bind(items.querySelector('.bill-item'));
 add.addEventListener('click',()=>{const row=items.querySelector('.bill-item').cloneNode(true);row.querySelector('select').value='';row.querySelector('.qty-input').value=1;items.appendChild(row);bind(row);update();});
 items.addEventListener('change',e=>{if(e.target.matches('.batch-select')){const opt=e.target.selectedOptions[0];const qty=e.target.closest('.bill-item').querySelector('.qty-input');if(opt.dataset.stock)qty.max=opt.dataset.stock;}});
 document.getElementById('billForm').addEventListener('submit',e=>{let valid=true;items.querySelectorAll('.bill-item').forEach(row=>{const opt=row.querySelector('select').selectedOptions[0];const qty=parseInt(row.querySelector('.qty-input').value||'0',10);if(!opt.value||qty<1||(opt.dataset.stock&&qty>parseInt(opt.dataset.stock,10)))valid=false;});if(!valid){e.preventDefault();alert('Choose a valid medicine batch and a quantity within available stock.');}});
 update();
})();
