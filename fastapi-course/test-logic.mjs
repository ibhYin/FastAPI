// 逻辑层测试：从 index.html 提取 <script id="logic"> 执行断言。
// 运行：node fastapi-course/test-logic.mjs
import { readFileSync } from 'node:fs';

const html = readFileSync(new URL('./index.html', import.meta.url), 'utf8');
const m = html.match(/<script id="logic">([\s\S]*?)<\/script>/);
if (!m) { console.error('FAIL: <script id="logic"> 块不存在'); process.exit(1); }
const L = new Function('window', m[1] + '\nreturn FastaLogic;')({});

let passed = 0, failed = 0;
function eq(name, actual, expected) {
  const a = JSON.stringify(actual), e = JSON.stringify(expected);
  if (a === e) { passed++; } else { failed++; console.error(`FAIL ${name}: got ${a}, want ${e}`); }
}

// --- normalizeBlank / judgeBlank ---
eq('normalizeBlank 去首尾空格', L.normalizeBlank(' 声明 '), '声明');
eq('normalizeBlank 忽略大小写', L.normalizeBlank('OK'), 'ok');
eq('judgeBlank 接受（带空格）', L.judgeBlank({accept: ['声明']}, ' 声明 '), true);
eq('judgeBlank 拒绝不匹配', L.judgeBlank({accept: ['声明']}, '声明式'), false);
eq('judgeBlank 多可接受答案', L.judgeBlank({accept: ['Query', 'Query()']}, 'Query()'), true);

// --- judgeCode（代码题判分）---
const codeQ = {
  checks: [
    {pattern: 'Annotated\\[int,\\s*Query', desc: '用 Annotated[int, Query(...)]'},
    {pattern: 'ge\\s*=\\s*0', desc: '有 ge=0 下限'},
  ],
  forbidden: [
    {pattern: 'if\\s+age', desc: '不要手写 if 判断'},
  ],
};
eq('judgeCode 全过', L.judgeCode(codeQ, 'age: Annotated[int, Query(ge=0)] = ...').ok, true);
eq('judgeCode 全过时 results 全 pass',
  L.judgeCode(codeQ, 'age: Annotated[int, Query(ge=0)] = ...').results.every((r) => r.pass), true);
const missOne = L.judgeCode(codeQ, 'age: Query(ge=0)');
eq('judgeCode 缺 Annotated 判失败', missOne.ok, false);
eq('judgeCode 失败项定位到对应检查', missOne.results[0], {desc: '用 Annotated[int, Query(...)]', pass: false});
eq('judgeCode 没写 ge 也失败', L.judgeCode(codeQ, 'age: Annotated[int, Query()]').ok, false);
const badCode = 'if age < 0:\n    pass\nage: Annotated[int, Query(ge=0)]';
const forbiddenHit = L.judgeCode(codeQ, badCode);
eq('judgeCode forbidden 命中判失败', forbiddenHit.ok, false);
eq('judgeCode forbidden 出现在结果里',
  forbiddenHit.results.some((r) => r.desc === '不应出现：不要手写 if 判断' && !r.pass), true);
eq('judgeCode 无 forbidden 也能判', L.judgeCode({checks: [{pattern: 'Query', desc: 'd'}]}, 'Query').ok, true);
eq('judgeCode 非法正则不崩溃、判失败',
  L.judgeCode({checks: [{pattern: '([unclosed', desc: '坏正则'}]}, 'anything').ok, false);
eq('judgeCode 大小写敏感', L.judgeCode({checks: [{pattern: 'Query', desc: 'd'}]}, 'query').ok, false);

// --- stateKey ---
eq('stateKey 格式', L.stateKey('l1', 'q111'), 'fastapi-course-v1:l1:q111');

// --- nextStatus 转换表 ---
eq('null+correct-first', L.nextStatus(null, 'correct-first'), 'ok');
eq('null+wrong', L.nextStatus(null, 'wrong'), 'wrong');
eq('null+again', L.nextStatus(null, 'again'), 'again');
eq('wrong+correct-retry', L.nextStatus('wrong', 'correct-retry'), 'fixed');
eq('wrong+wrong', L.nextStatus('wrong', 'wrong'), 'wrong');
eq('ok+wrong 不回退', L.nextStatus('ok', 'wrong'), 'ok');
eq('fixed+wrong 不回退', L.nextStatus('fixed', 'wrong'), 'fixed');
eq('again+mastered', L.nextStatus('again', 'mastered'), 'fixed');
eq('fixed+mastered 不变', L.nextStatus('fixed', 'mastered'), 'fixed');
eq('ok+mastered 不变', L.nextStatus('ok', 'mastered'), 'ok');

// --- loadState / saveState（store 打桩）---
function makeStore(data) {
  return {
    getItem: (k) => (k in data ? data[k] : null),
    setItem: (k, v) => { data[k] = v; },
    removeItem: (k) => { delete data[k]; },
  };
}
eq('loadState 读本课键、忽略他课', L.loadState(makeStore({
  'fastapi-course-v1:l1:q111': JSON.stringify({status: 'ok'}),
  'fastapi-course-v1:l1:q112': JSON.stringify({status: 'again'}),
  'fastapi-course-v1:l2:q211': JSON.stringify({status: 'ok'}),
}), 'l1', ['q111', 'q112']), {q111: 'ok', q112: 'again'});
eq('loadState 忽略坏 JSON', L.loadState(makeStore({
  'fastapi-course-v1:l1:q111': 'not-json',
  'fastapi-course-v1:l1:q112': JSON.stringify({status: 'ok'}),
}), 'l1', ['q111', 'q112']), {q112: 'ok'});
eq('loadState 存储抛异常返回空对象', L.loadState({getItem() { throw new Error('quota'); }}, 'l1', ['q111']), {});

const saveData = {};
L.saveState(makeStore(saveData), 'l1', 'q111', 'fixed');
eq('saveState 写入 JSON', saveData['fastapi-course-v1:l1:q111'], JSON.stringify({status: 'fixed'}));
L.saveState({setItem() { throw new Error('quota'); }}, 'l1', 'q111', 'ok'); // 不应抛出
eq('saveState 存储抛异常不崩溃', true, true);

// --- safeStorage：存储被禁（属性访问抛/探针抛）时返回 null，页面不得白屏 ---
const withWindow = (w) => new Function('window', m[1] + '\nreturn FastaLogic;')(w);
const fakeStore = {getItem: () => null, setItem: () => {}, removeItem: () => {}};
eq('safeStorage 可用存储原样返回', withWindow({localStorage: fakeStore}).safeStorage(), fakeStore);
eq('safeStorage 属性访问抛异常返回 null', withWindow({get localStorage() { throw new Error('blocked'); }}).safeStorage(), null);
eq('safeStorage 探针写入抛异常返回 null', (() => {
  const bad = {getItem: () => null, setItem: () => { throw new Error('quota'); }, removeItem: () => {}};
  return withWindow({localStorage: bad}).safeStorage();
})(), null);

// --- lessonStatus / reviewList ---
eq('lessonStatus 未开始', L.lessonStatus({}, ['q1']), 'todo');
eq('lessonStatus 进行中(wrong)', L.lessonStatus({q1: 'ok', q2: 'wrong'}, ['q1', 'q2']), 'in-progress');
eq('lessonStatus 已完成', L.lessonStatus({q1: 'ok', q2: 'fixed'}, ['q1', 'q2']), 'done');
eq('lessonStatus 进行中(again)', L.lessonStatus({q1: 'again'}, ['q1']), 'in-progress');
eq('reviewList 只收 wrong|again', L.reviewList({q1: 'ok', q2: 'wrong', q3: 'again', q4: 'fixed'}), ['q2', 'q3']);

console.log(failed === 0 ? `ALL PASS (${passed} assertions)` : `${failed} FAILED, ${passed} passed`);
process.exit(failed === 0 ? 0 : 1);
