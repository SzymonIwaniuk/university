'use strict';
// Shared pieces: printAsync (as in node1.js) and task(n) wrapping it in a Promise.

// Random delay of 500-1499 ms, as in the program from the lab page.
function printAsync(s, cb) {
  const delay = Math.floor(Math.random() * 1000 + 500);
  setTimeout(() => {
    console.log(s);
    if (cb) cb();
  }, delay);
}

// task(n): a Promise resolved after n has been printed.
function task(n) {
  return new Promise((resolve) => {
    printAsync(n, () => resolve(n));
  });
}

// Completion log: lets us check that tasks finished in the required order.
function expectedOrder(m) {
  const out = [];
  for (let i = 1; i <= m; i++) for (let n = 1; n <= 3; n++) out.push(`${i}.${n}`);
  return out;
}

function verifyOrder(log, m) {
  const want = expectedOrder(m);
  const ok = log.length === want.length && log.every((x, i) => x === want[i]);
  console.log(ok ? `order OK (${log.length} tasks in the required order)` : `order BROKEN: ${log.join(' ')}`);
  if (!ok) process.exitCode = 1;
}

module.exports = { printAsync, task, verifyOrder };
