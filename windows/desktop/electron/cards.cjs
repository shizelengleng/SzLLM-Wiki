'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { randomUUID } = require('node:crypto');
const { createSchedule, rate } = require('../plugins/flashcards/src/scheduler.cjs');

function read(file) {
  let raw;
  try {
    raw = fs.readFileSync(file, 'utf8');
  } catch (err) {
    if (err.code === 'ENOENT') return { enabled: false, cards: [] };
    throw err;
  }
  const data = JSON.parse(raw);
  if (typeof data?.enabled !== 'boolean' || !Array.isArray(data.cards) ||
      data.cards.some(c => !c?.id || !Number.isSafeInteger(c.revision) ||
        !Number.isSafeInteger(c.schedule?.due)) ||
      new Set(data.cards.map(c => c.id)).size !== data.cards.length) {
    throw new Error('记忆卡数据异常，已停止写入');
  }
  return data;
}

function commit(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const tmp = file + '.' + randomUUID() + '.tmp';
  const fd = fs.openSync(tmp, 'wx', 0o600);
  try {
    try {
      fs.writeFileSync(fd, JSON.stringify(data));
      fs.fsyncSync(fd);
    } finally {
      fs.closeSync(fd);
    }
    fs.renameSync(tmp, file);
  } catch (err) {
    try { fs.unlinkSync(tmp); } catch { /* Preserve the original error. */ }
    throw err;
  }
}

function update(cards, request) {
  const { action, card } = request;
  const saving = action === 'save';
  const id = saving ? card?.id || randomUUID() : request.id;
  if (typeof id !== 'string' || !id.trim()) throw new Error('卡片 ID 无效');
  const index = cards.findIndex(c => c.id === id);
  const old = cards[index];
  const revision = saving ? card?.revision ?? request.revision : request.revision;
  // Both views must submit the version they actually displayed.
  if (old ? revision !== old.revision : !saving || (revision ?? 0) !== 0) {
    throw new Error('卡片已更新或删除，请刷新后重试');
  }
  if (action === 'delete') {
    cards.splice(index, 1);
    return;
  }
  if (action === 'rate') {
    old.schedule = rate(old.schedule, request.rating);
    old.revision++;
    return;
  }

  const { front = old?.front ?? '', back = old?.back ?? '',
    deck = old?.deck ?? '', source = old?.source ?? null,
    mask = old?.mask ?? null } = card ?? {};
  if ([front, back, deck].some(v => typeof v !== 'string') ||
      (!front.trim() && !mask)) throw new Error('请填写卡片正面或设置图片遮挡');
  // Store references as snapshots; never resolve or modify the source file.
  const next = { id, front, back, deck, source, mask,
    revision: (old?.revision ?? 0) + 1, schedule: old?.schedule ?? createSchedule() };
  if (old) cards[index] = next;
  else cards.push(next);
}

function handle(dir, request) {
  if (!dir || typeof dir !== 'string' || !dir.trim()) throw new Error('缺少学科目录');
  const media = path.join(dir,'images');
  if(request.action==='image'){
    if(!/^[a-f0-9]{64}$/.test(request.id))throw Error('image');
    const bytes=fs.readFileSync(path.join(media,request.id+'.png'));
    if(require('node:crypto').createHash('sha256').update(bytes).digest('hex')!==request.id)throw Error('image changed');
    return bytes;
  }
  const file = path.join(dir, 'cards.json');
  const data = read(file);
  switch (request?.action) {
    case 'list':
      break;
    case 'toggle':
      if (typeof request.enabled !== 'boolean') throw new TypeError('enabled 必须是布尔值');
      data.enabled = request.enabled;
      commit(file, data);
      break;
    case 'save':
    case 'delete':
    case 'rate':
      if (!data.enabled) throw new Error('记忆卡模组未启用');
      if(request.action==='save' && request.card?.mask?.rect){
        const {mask}=request.card;
        const [x,y,w,h]=mask.rect;
        if(![x,y,w,h].every(n=>Number.isFinite(n)&&n>=0)||w*h===0||x+w>1.000001||y+h>1.000001)throw Error('region');
        let bytes=request.image;
        if(bytes){
          bytes=Buffer.from(bytes);
          if(bytes.length>8388608||bytes.readUInt32BE(0)!==0x89504e47)throw Error('PNG');
          mask.id=require('node:crypto').createHash('sha256').update(bytes).digest('hex');
        }
        if(!/^[a-f0-9]{64}$/.test(mask.id))throw Error('image');
        fs.mkdirSync(media,{recursive:true});
        const dest=path.join(media,mask.id+'.png');
        if(bytes&&!fs.existsSync(dest)){
          const tmp=dest+'.'+randomUUID();
          try{fs.writeFileSync(tmp,bytes,{flag:'wx'});fs.renameSync(tmp,dest)}
          finally{if(fs.existsSync(tmp))fs.unlinkSync(tmp)}
        }
        if(!fs.existsSync(dest))throw Error('image missing');
      }
      update(data.cards, request);
      commit(file, data);
      break;
    default:
      throw new Error('未知记忆卡操作');
  }
  return { enabled: data.enabled, cards: data.cards.map(({ schedule, ...card }) =>
    ({ ...card, due: schedule.due })) };
}

module.exports = { handle };
