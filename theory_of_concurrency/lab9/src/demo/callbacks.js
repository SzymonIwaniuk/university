'use strict';
// Way 1: nested callbacks.
const { printAsync } = require('../common');
printAsync('1', () => {
  printAsync('2', () => {
    printAsync('3', () => {
      console.log('done!');
    });
  });
});
