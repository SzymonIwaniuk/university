'use strict';
// Way 4: async/await.
const { task } = require('../common');
async function run() {
  await task(1);
  await task(2);
  await task(3);
  console.log('done!');
}
run();
