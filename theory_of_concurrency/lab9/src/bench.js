'use strict';
// Task 2 measurements: every measurement is a separate node process, variants interleaved.
//   node src/bench.js <directory> <file.csv>
const { spawnSync } = require('child_process');
const fs = require('fs');

const dir = process.argv[2];
const outFile = process.argv[3];
const script = require('path').join(__dirname, 'count_lines.js');

function run(mode, limit, pool) {
  const args = [script, dir, '--mode', mode, '--limit', String(limit), '--quiet', '--json'];
  const env = { ...process.env };
  if (pool) env.UV_THREADPOOL_SIZE = String(pool);
  const r = spawnSync(process.execPath, args, { env, encoding: 'utf8' });
  if (r.status !== 0) throw new Error(`run failed: ${r.stderr}`);
  return JSON.parse(r.stdout);
}

// configs: list of {variant, param, mode, limit, pool}; reps rounds, variants interleaved.
function experiment(name, configs, reps, rows, expected) {
  for (let rep = 1; rep <= reps; rep++) {
    for (const c of configs) {
      const r = run(c.mode, c.limit, c.pool);
      if (expected.total !== null && r.total !== expected.total) throw new Error(`sum ${r.total} != ${expected.total}`);
      expected.total = r.total;
      rows.push([name, c.variant, c.param, rep, r.files, r.total, r.walk_ms.toFixed(3), r.count_ms.toFixed(3)]);
    }
    process.stdout.write(`${name}: rep ${rep}/${reps}\n`);
  }
}

const rows = [];
const expected = { total: null };

// warm-up of the file cache, results discarded
for (let i = 0; i < 3; i++) for (const m of ['blocking', 'seq', 'par']) run(m, 1, 0);

experiment('main', [
  { variant: 'blocking', param: 0, mode: 'blocking', limit: 1, pool: 0 },
  { variant: 'seq', param: 1, mode: 'seq', limit: 1, pool: 0 },
  { variant: 'par', param: 0, mode: 'par', limit: 1, pool: 0 },
], 31, rows, expected);

experiment('limit', [1, 2, 4, 8, 16, 32, 64, 128, 256, 1000].map((k) => ({
  variant: 'limit', param: k, mode: 'limit', limit: k, pool: 0 })), 15, rows, expected);

experiment('pool', [1, 2, 4, 8, 16].map((p) => ({
  variant: 'par', param: p, mode: 'par', limit: 1, pool: p })), 15, rows, expected);

fs.writeFileSync(outFile, ['experiment,variant,param,rep,files,total_lines,walk_ms,count_ms',
  ...rows.map((r) => r.join(','))].join('\n') + '\n');
console.log(`wrote ${rows.length} rows to ${outFile}, total lines ${expected.total}`);
