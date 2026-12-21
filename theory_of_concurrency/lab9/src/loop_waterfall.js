'use strict';
// Task 1b: loop(m) built with async.waterfall (the async library).
const async = require('async');
const { printAsync, verifyOrder } = require('./common');

const t0 = Date.now();
const log = [];

// A waterfall step receives the result of the previous step (prev) and a callback cb.
// The first step has no predecessor, so it receives only cb.
function step(i, n) {
  return (...args) => {
    const cb = args.pop();
    const prev = args[0]; // undefined for the first step
    printAsync(n, () => {
      log.push(`${i}.${n}`);
      console.log(`  iteration ${i}, task ${n} done (previous: ${prev}, t = ${Date.now() - t0} ms)`);
      cb(null, `${i}.${n}`); // the result is passed to the next step
    });
  };
}

// loop(m): a list of 3m steps run one after another by a single waterfall call.
function loop(m, done) {
  const steps = [];
  for (let i = 1; i <= m; i++) for (let n = 1; n <= 3; n++) steps.push(step(i, n));
  async.waterfall(steps, done);
}

const m = Number(process.argv[2] || 3);
loop(m, (err, last) => {
  if (err) throw err;
  console.log(`finished: ${m} iterations in ${Date.now() - t0} ms, last result ${last}`);
  verifyOrder(log, m);
});
