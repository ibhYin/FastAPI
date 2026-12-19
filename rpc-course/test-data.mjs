// 课程数据铁律校验：运行 node rpc-course/test-data.mjs
// 先用故意违规的 fixture 证明每条规则能抓出违规，再校验真实 COURSE。
import { readFileSync } from 'node:fs';

const html = readFileSync(new URL('./index.html', import.meta.url), 'utf8');
const m = html.match(/<script id="course-data">([\s\S]*?)<\/script>/);
let COURSE = null;
if (m) {
  try { COURSE = new Function(m[1] + '\nreturn COURSE;')(); } catch (e) { COURSE = null; }
}

let failed = 0;
function check(name, cond, detail = '') {
  if (!cond) { failed++; console.error(`FAIL ${name}${detail ? ': ' + detail : ''}`); }
}

// ---- 校验器：违规返回字符串数组（前缀 R1~R6），空数组 = 通过 ----
function validateCourse(course) {
  const errs = [];
  if (!Array.isArray(course) || course.length === 0) return ['R0: COURSE 必须是非空数组'];
  const lessonIds = new Set();
  for (const lesson of course) {
    if (!lesson.id || lessonIds.has(lesson.id)) errs.push(`R6: 课 id 缺失或重复 ${lesson.id}`);
    lessonIds.add(lesson.id);
    if (lesson.wip) continue; // 建设中的课只有元数据，不校验内容
    const sectionIds = new Set();
    const quizIds = new Set();
    const priorSections = new Set();
    let total = 0;
    const kinds = new Set();
    for (const sec of lesson.sections) {
      if (sectionIds.has(sec.id)) errs.push(`R6: 小节 id 重复 ${sec.id}`);
      sectionIds.add(sec.id);
      const quizzes = sec.blocks.filter((b) => b.type === 'quiz');
      if (quizzes.length < 2 || quizzes.length > 3) errs.push(`R5: 小节 ${sec.id} quiz 数 ${quizzes.length} 不在 2~3`);
      for (const b of quizzes) {
        total++;
        kinds.add(b.kind);
        if (quizIds.has(b.id)) errs.push(`R6: 题目 id 重复 ${b.id}`);
        quizIds.add(b.id);
        // R1: ref 必须是包含它的小节，或同课中更早的小节（答案在上文）
        if (b.ref !== sec.id && !priorSections.has(b.ref)) errs.push(`R1: ${b.id} 的 ref ${b.ref} 不在上文小节中`);
        if (!b.explain || !b.explain.includes('见 ')) errs.push(`R4: ${b.id} 的 explain 需非空且含"见 "`);
        if (b.kind === 'choice') {
          const n = (b.options || []).length;
          const oks = (b.options || []).filter((o) => o.ok).length;
          if (n < 3 || n > 4 || oks !== 1) errs.push(`R2: ${b.id} 的 options 需 3~4 项且恰一个 ok`);
        } else if (b.kind === 'blank') {
          if (!b.accept || b.accept.length === 0) {
            errs.push(`R3: ${b.id} 的 accept 不能为空`);
          } else {
            const refSec = b.ref === sec.id ? sec : lesson.sections.find((s) => s.id === b.ref);
            const refHtml = refSec ? refSec.blocks.filter((x) => x.type === 'text').map((x) => x.html).join('') : '';
            for (const a of b.accept) {
              if (!refHtml.includes(a)) errs.push(`R3: ${b.id} 的答案"${a}"未出现在上文正文`);
            }
          }
        } else if (b.kind === 'qa') {
          if (!b.answer) errs.push(`R4: ${b.id} 缺参考答案`);
          if (!Array.isArray(b.points) || b.points.length === 0 || b.points.some((p) => !p)) errs.push(`R4: ${b.id} 缺自评要点 points`);
        } else {
          errs.push(`R0: ${b.id} 的 kind 非法`);
        }
      }
      priorSections.add(sec.id);
    }
    if (lesson.num <= 6) {
      if (total < 12 || total > 18) errs.push(`R5: 第 ${lesson.num} 课总题数 ${total} 不在 12~18`);
      for (const k of ['choice', 'blank', 'qa']) {
        if (!kinds.has(k)) errs.push(`R5: 第 ${lesson.num} 课缺少题型 ${k}`);
      }
    }
  }
  return errs;
}

// ---- fixture：证明每条规则都能抓出违规 ----
function baseFixture() {
  return {
    id: 'l9', num: 9, title: '测试课', wip: false,
    sections: [{
      id: 's91', heading: '9.1 测试小节',
      blocks: [
        {type: 'text', html: '<p>这里有 反射 和 粘包。</p>'},
        {type: 'quiz', id: 'q91a', kind: 'choice', ref: 's91', prompt: 'p', explain: '见 9.1',
          options: [{t: 'a', ok: false}, {t: 'b', ok: true}, {t: 'c', ok: false}]},
        {type: 'quiz', id: 'q91b', kind: 'blank', ref: 's91', prompt: '____', accept: ['反射'], explain: '见 9.1'},
      ],
    }],
  };
}

check('fixture 基准自身合法', validateCourse([baseFixture()]).length === 0,
  JSON.stringify(validateCourse([baseFixture()])));

function mut(name, rulePrefix, mutate) {
  const fx = baseFixture();
  mutate(fx);
  const errs = validateCourse([fx]);
  check(`fixture ${name}`, errs.some((e) => e.startsWith(rulePrefix)),
    `期望命中 ${rulePrefix}，实际 ${JSON.stringify(errs)}`);
}

mut('R1 ref 指向不存在的小节', 'R1', (fx) => { fx.sections[0].blocks[1].ref = 's99'; });
mut('R2 两个 ok', 'R2', (fx) => { fx.sections[0].blocks[1].options[0].ok = true; });
mut('R2 只有 2 个选项', 'R2', (fx) => { fx.sections[0].blocks[1].options.pop(); });
mut('R3 accept 词不在正文', 'R3', (fx) => { fx.sections[0].blocks[2].accept = ['不存在的词']; });
mut('R3 accept 为空', 'R3', (fx) => { fx.sections[0].blocks[2].accept = []; });
mut('R4 explain 缺"见 "', 'R4', (fx) => { fx.sections[0].blocks[1].explain = '好解析'; });
mut('R4 qa 缺参考答案', 'R4', (fx) => {
  fx.sections[0].blocks[2] = {type: 'quiz', id: 'q91c', kind: 'qa', ref: 's91', prompt: 'p', answer: '', points: ['x'], explain: '见 9.1'};
});
mut('R4 qa 缺要点', 'R4', (fx) => {
  fx.sections[0].blocks[2] = {type: 'quiz', id: 'q91c', kind: 'qa', ref: 's91', prompt: 'p', answer: 'a', explain: '见 9.1'};
});
mut('R5 小节只有 1 题', 'R5', (fx) => { fx.sections[0].blocks.pop(); });
mut('R5 正式课总题数不足', 'R5', (fx) => { fx.num = 1; });
mut('R5 正式课缺问答题型', 'R5', (fx) => {
  fx.num = 1;
  fx.sections[0].blocks[2] = {type: 'quiz', id: 'q91d', kind: 'blank', ref: 's91', prompt: 'p', accept: ['反射'], explain: '见 9.1'};
});
mut('R6 题目 id 重复', 'R6', (fx) => { fx.sections[0].blocks[2].id = 'q91a'; });
mut('R6 小节 id 重复', 'R6', (fx) => {
  fx.sections.push(JSON.parse(JSON.stringify(fx.sections[0])));
});

// ---- 真实 COURSE ----
check('course-data 块已定义 COURSE', Array.isArray(COURSE), '提取不到 COURSE，先完成任务 2 步骤 3');
if (Array.isArray(COURSE)) {
  check('共 6 课', COURSE.length === 6, `实际 ${COURSE.length}`);
  check('第 1~2 课可学', COURSE[0] && COURSE[0].wip === false && COURSE[1] && COURSE[1].wip === false && COURSE[2] && COURSE[2].wip === false && COURSE[3] && COURSE[3].wip === false && COURSE[4] && COURSE[4].wip === false && COURSE[5] && COURSE[5].wip === false);
  const errs = validateCourse(COURSE);
  check('铁律校验通过', errs.length === 0, JSON.stringify(errs, null, 2));
}

console.log(failed === 0 ? 'DATA PASS' : `${failed} FAILED`);
process.exit(failed === 0 ? 0 : 1);
