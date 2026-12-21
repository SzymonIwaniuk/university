'use strict';
// Way 3: a chain of promises.
const { task } = require('../common');
task(1)
  .then((n) => { console.log('task', n, 'done'); return task(2); })
  .then((n) => { console.log('task', n, 'done'); return task(3); })
  .then((n) => { console.log('task', n, 'done'); console.log('done!'); });
