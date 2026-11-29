import fs from 'node:fs';

import path from 'node:path';
const htmlPath = path.join(import.meta.dirname, 'evidence_outputs', 'audit_workbench.html');
const raw = fs.readFileSync(htmlPath, 'utf8');
const has = (s) => raw.includes(s);
const count = (re) => (raw.match(new RegExp(re, 'g')) || []).length;

console.log('=== 镜头 A：样本1 全绿 ===');
console.log('  样本1 区块存在:', has('反家庭暴力法》第四章节选'));
console.log('  row-pass 行数(样本1 的 8 行应全在此):', count('class="row-pass"'));
console.log('  清单通过标记处数:', count('清单通过'));

console.log('');
console.log('=== 镜头 B：L7 / L8 点击高亮 ===');
for (const L of ['L7', 'L8']) {
  const id = 'sample_02_protection_case-' + L;
  console.log('  id=' + id + ' 存在:', has('id="' + id + '"'));
  console.log('  onclick 指向该 id:', has("jumpToLine('" + id + "')"));
}
console.log('  jumpToLine 函数定义:', has('function jumpToLine'));
console.log('  highlight 样式:', has('.src-line.highlight'));
console.log('  row-fail 行数:', count('class="row-fail"'));
console.log('  编造责任方提示条数:', count('疑似编造责任方'));

console.log('');
console.log('=== 镜头 C：指标卡片与法条折叠栏 ===');
const cards = raw.split(/<div class='ind-card/).slice(1);
console.log('  卡片总数:', cards.length);
for (const id of ['V2_AGGRAVATED_CIRC', 'T1_URGENT_24H', 'V3_FORENSIC_LIGHT', 'V4_FORENSIC_SEVERE']) {
  const c = cards.find((x) => x.includes(id));
  if (!c) {
    console.log('  ' + id + ': 未找到卡片');
    continue;
  }
  const head = c.slice(0, 60).replace(/\s+/g, ' ');
  const badge = c.match(/badge-(yes|unk|fail)[^>]*>([^<]*)</);
  console.log('  ' + id + ':');
  console.log('     卡片class头 = ' + head);
  console.log('     含 <details> 折叠法条: ' + c.includes('<details>'));
  console.log('     含官方链接: ' + c.includes("href='https://"));
  console.log('     答案徽章 = ' + (badge ? badge[2] : 'n/a'));
}
console.log('');
console.log('  badge-unk 总数(UNKNOWN 应有 5 个):', count('badge-unk'));
console.log('  details 总数(法条折叠 7 个):', count('<details>'));
console.log('  证据齐备度文案:', (raw.match(/法定证据齐备度: <b>([^<]+)<\/b>/) || [])[1]);
