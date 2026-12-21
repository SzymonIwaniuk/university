'use strict';
// Example from the lab page (node1.js): three calls start together, so the order is random.
const { printAsync } = require('../common');
printAsync('1');
printAsync('2');
printAsync('3');
console.log('done!');
