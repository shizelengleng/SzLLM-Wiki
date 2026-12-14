function readStudyTurns() {
  const turns = [];
  const messages = [...document.querySelectorAll('.ds-message')];
  for (let i=0; i+1<messages.length; i+=2) {
    const student=messages[i], reply=messages[i+1];
    const body=reply.querySelector('.ds-assistant-message-main-content');
    if (student.querySelector('.ds-markdown,.ds-think-content') || !body) {
      if (i+2===messages.length && !body) break;
      throw Error('无法确认问答顺序，请加载完整对话后重试');
    }
    const clone=body.cloneNode(true);
    for (const el of clone.querySelectorAll('button,script,style,.ds-think-content,[aria-hidden=true]:not(.katex-html)')) el.remove();
    for (const math of clone.querySelectorAll('.katex')) {
      const tex=math.querySelector('annotation')?.textContent;
      if (tex) math.replaceWith('$'+tex+'$');
    }
    for (const br of clone.querySelectorAll('br')) br.replaceWith('\n');
    for (const el of clone.querySelectorAll('p,div,li,tr,pre,h1,h2,h3,h4')) el.append('\n');
    for (const el of clone.querySelectorAll('th,td')) el.append('\t');
    const answer=clone.textContent.replace(/\n{3,}/g,'\n\n').trim();
    if (answer) turns.push({question:globalThis.studyExplainPrompt && student.innerText.trim().startsWith(globalThis.studyExplainPrompt.trim()) ? student.innerText.trim().slice(globalThis.studyExplainPrompt.trim().length).trim() : student.innerText.trim(),answer});
  }
  return turns;
}
