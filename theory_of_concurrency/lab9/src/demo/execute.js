'use strict';
// Way 2: a list of tasks run one by one by execute(), without nesting.
const { printAsync } = require('../common');

function execute(tasks, done) {
  function iterate(index) {
    if (index === tasks.length) return done();
    tasks[index](() => iterate(index + 1)); // the callback starts the next task
  }
  iterate(0);
}

const mk = (n) => (cb) => printAsync(String(n), cb);
execute([mk(1), mk(2), mk(3)], () => console.log('done!'));
