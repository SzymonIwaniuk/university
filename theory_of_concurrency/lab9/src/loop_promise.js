'use strict';
// Task 1a: loop(m) built from Promises, based on node1c.js.
const { task, verifyOrder } = require('./common');

const t0 = Date.now();
const log = [];

// One step = task(n) + a log entry + a message with the time since start.
function step(i, n) {
  return () =>
    task(n).then(() => {
      log.push(`${i}.${n}`);
      console.log(`  iteration ${i}, task ${n} done (t = ${Date.now() - t0} ms)`);
    });
}

// loop(m) returns a Promise; iteration i+1 starts only after task 3 of iteration i.
function loop(m, i = 1) {
  if (i > m) return Promise.resolve();
  return step(i, 1)()
    .then(step(i, 2))
    .then(step(i, 3))
    .then(() => loop(m, i + 1));
}

const m = Number(process.argv[2] || 3);
loop(m).then(() => {
  console.log(`finished: ${m} iterations in ${Date.now() - t0} ms`);
  verifyOrder(log, m);
});
