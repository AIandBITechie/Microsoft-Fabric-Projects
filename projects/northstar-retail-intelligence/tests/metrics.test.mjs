import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {metrics,filterRows,groups} from '../dashboard/dist/metrics.mjs';
const data=JSON.parse(readFileSync(new URL('../dashboard/dist/data.json',import.meta.url))),rows=data.rows;
const cents=n=>Math.round(n*100);
const base={from:'2025-01-01',to:'2026-11-30'};
test('browser full-batch totals agree with the independently fixed acceptance baseline',()=>{
 const m=metrics(rows);assert.equal(cents(m.revenue),526372324);assert.equal(cents(m.profit),203005850);assert.equal(m.orders,13812);assert.equal(cents(m.freight),11178960);
});
test('orders and delivery metrics do not double count line items',()=>{
 const line={OrderID:'A',CustomerKey:1,NetRevenue:100,Contribution:30,ReturnedQty:0,ShippedOrder:1,LateOrder:1,Freight:4};
 const m=metrics([line,{...line,ReturnedQty:1},{...line,OrderID:'B',LateOrder:0}]);
 assert.equal(m.orders,2);assert.equal(m.onTime,.5);assert.equal(m.returnRate,.5);assert.equal(m.aov,150);
});
test('zero revenue, no shipped orders and empty selections avoid NaN',()=>{
 assert.equal(metrics([]).margin,null);assert.equal(metrics([]).onTime,null);
 assert.equal(metrics(rows.filter(r=>r.Channel==='Store')).onTime,null);
});
test('shared filters compose exactly and reset restores all rows',()=>{
 const f=filterRows(rows,{...base,from:'2026-07-01',Region:'West',Channel:'Web',Category:'Winter',Segment:'Pro'});
 assert.ok(f.length>0);assert.ok(f.every(r=>r.Date>='2026-07-01'&&r.Region==='West'&&r.Channel==='Web'&&r.Category==='Winter'&&r.Segment==='Pro'));
 assert.equal(filterRows(rows,base).length,27788);
 assert.equal(filterRows(rows,{from:'2026-11-30',to:'2026-01-01'}).length,0);
});
test('category revenue is additive, but margin is weighted',()=>{
 const g=groups(rows,'Category');assert.equal(cents(g.reduce((a,r)=>a+r.revenue,0)),cents(metrics(rows).revenue));
 const weighted=g.reduce((a,r)=>a+r.margin*r.revenue,0)/g.reduce((a,r)=>a+r.revenue,0);assert.ok(Math.abs(weighted-metrics(rows).margin)<1e-10);
});
test('search is case-insensitive and keeps date constraints',()=>{
 const f=filterRows(rows,{...base,search:rows[0].OrderID.toLowerCase()});assert.ok(f.length>0);assert.ok(f.every(r=>r.OrderID===rows[0].OrderID));
 assert.equal(filterRows(rows,{...base,search:'does-not-exist'}).length,0);
});
