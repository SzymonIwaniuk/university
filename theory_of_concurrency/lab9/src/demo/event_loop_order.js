'use strict';
// Order: synchronous code, nextTick, microtasks (Promise), timers, setImmediate.
console.log('A: synchronous code');
setTimeout(() => console.log('E: setTimeout 0 ms (timers queue)'), 0);
setImmediate(() => console.log('F: setImmediate (check phase)'));
Promise.resolve().then(() => console.log('D: Promise.then (microtask queue)'));
process.nextTick(() => console.log('C: process.nextTick'));
console.log('B: end of synchronous code');
