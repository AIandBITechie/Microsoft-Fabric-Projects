export const sum=(rows,k)=>rows.reduce((n,r)=>n+r[k],0);
export function metrics(rows){
 const orders=new Set(rows.map(r=>r.OrderID)),shipped=new Map(),buyers=new Set();
 rows.forEach(r=>{buyers.add(r.CustomerKey);if(r.ShippedOrder)shipped.set(r.OrderID,r.LateOrder)});
 const revenue=sum(rows,'NetRevenue'),profit=sum(rows,'Contribution'),returned=new Set(rows.filter(r=>r.ReturnedQty>0).map(r=>r.OrderID));
 return {revenue,profit,margin:revenue?profit/revenue:null,orders:orders.size,customers:buyers.size,aov:orders.size?revenue/orders.size:null,refunds:sum(rows,'RefundAmount'),returnRate:orders.size?returned.size/orders.size:null,shipped:shipped.size,late:[...shipped.values()].reduce((a,b)=>a+b,0),onTime:shipped.size?1-[...shipped.values()].reduce((a,b)=>a+b,0)/shipped.size:null,freight:sum(rows,'Freight')};
}
export function filterRows(rows,f){return rows.filter(r=>r.Date>=f.from&&r.Date<=f.to&&['Region','Channel','Category','Segment'].every(k=>!f[k]||r[k]===f[k])&&(!f.search||r.OrderID.toLowerCase().includes(f.search.toLowerCase())||r.Product.toLowerCase().includes(f.search.toLowerCase())))}
export function groups(rows,key){const m=new Map();rows.forEach(r=>{const k=key==='Month'?r.Date.slice(0,7):r[key];if(!m.has(k))m.set(k,[]);m.get(k).push(r)});return [...m].map(([label,r])=>({label,...metrics(r),lines:r.length}));}
