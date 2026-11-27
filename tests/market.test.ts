import test from 'node:test';
import assert from 'node:assert/strict';
import { median, money, cutoffDate, monthlySeries, areaBucket, type Trade } from '../src/market';
test('만원 단위 금액은 억과 만 단위를 손실 없이 표시한다',()=>{assert.equal(money(105000),'10억 5,000만');assert.equal(money(9500),'9,500만');assert.equal(money(100000),'10억');});
test('중위값은 짝수 건의 중앙 두 값을 평균하고 입력을 변경하지 않는다',()=>{const prices=[90000,50000,100000,60000];assert.equal(median(prices),75000);assert.deepEqual(prices,[90000,50000,100000,60000]);assert.equal(median([9,2,3]),3);assert.equal(median([]),0);});
test('기간 계산은 월말과 윤년 경계를 보정한다',()=>{assert.equal(cutoffDate('2026-03-31',1),'2026-02-28');assert.equal(cutoffDate('2024-03-31',1),'2024-02-29');assert.equal(cutoffDate('2026-01-25',3),'2025-10-25');});
test('거래가 없는 달은 0원으로 표시하지 않고 면적 그룹을 혼합하지 않는다',()=>{const rows:Trade[]=[{id:'1',apt:'a',date:'2026-11-01',price:100000,area:84.98,floor:5},{id:'2',apt:'a',date:'2026-11-02',price:120000,area:84.4,floor:7}];const points=monthlySeries(rows,'2026-11-25',3);assert.deepEqual(points.map(p=>p.value),[null,null,110000]);assert.equal(points[2].count,2);assert.equal(areaBucket(84.98),84);assert.equal(areaBucket(59.99),59);});
