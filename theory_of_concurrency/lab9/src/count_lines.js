'use strict';
// Task 2: number of lines in all files of a directory tree.
//   node src/count_lines.js <katalog> --mode blocking|seq|par|limit [--limit k] [--quiet] [--json]
const fs = require('fs');
const path = require('path');
const walkdir = require('walkdir');

const NEWLINE = /\r\n|[\n\r\u0085\u2028\u2029]/g;

// List of files (no directories), sorted so that the start order is repeatable.
function listFiles(dir) {
  const entries = walkdir.sync(dir, { return_object: true });
  return Object.keys(entries).filter((p) => entries[p].isFile()).sort();
}

// Counting lines with a read stream (snippet from the lab page).
function countFile(file, cb) {
  let count = 0;
  fs.createReadStream(file)
    .on('data', (chunk) => {
      count += chunk.toString('utf8').split(NEWLINE).length - 1;
    })
    .on('end', () => cb(null, count))
    .on('error', (err) => cb(err));
}

// Reference version: blocking readFileSync, no callbacks.
function runBlocking(files, onFile, done) {
  for (const f of files) onFile(f, fs.readFileSync(f, 'utf8').split(NEWLINE).length - 1);
  done();
}

// Version 1: sequential. The next file starts only after 'end' of the previous one.
function runSeq(files, onFile, done) {
  function next(i) {
    if (i === files.length) return done();
    countFile(files[i], (err, c) => {
      if (err) throw err;
      onFile(files[i], c);
      next(i + 1);
    });
  }
  next(0);
}

// Version 2: concurrent. All files start at once; a counter of pending files (fork pattern).
function runPar(files, onFile, done) {
  let pending = files.length;
  if (pending === 0) return done();
  files.forEach((f) => {
    countFile(f, (err, c) => {
      if (err) throw err;
      onFile(f, c);
      if (--pending === 0) done();
    });
  });
}

// Extension: at most k files in flight (k = 1 is version 1, k >= number of files is version 2).
function runLimited(files, k, onFile, done) {
  let next = 0;
  let running = 0;
  let finished = 0;
  function launch() {
    while (running < k && next < files.length) {
      const f = files[next++];
      running++;
      countFile(f, (err, c) => {
        if (err) throw err;
        running--;
        finished++;
        onFile(f, c);
        if (finished === files.length) done();
        else launch();
      });
    }
  }
  if (files.length === 0) return done();
  launch();
}

function main() {
  const args = process.argv.slice(2);
  const opt = (name, def) => {
    const i = args.indexOf(name);
    return i < 0 ? def : args[i + 1];
  };
  const dir = args[0];
  const mode = opt('--mode', 'par');
  const limit = Number(opt('--limit', 1));
  const quiet = args.includes('--quiet');
  const json = args.includes('--json');

  const w0 = process.hrtime.bigint();
  const files = listFiles(dir);
  const t0 = process.hrtime.bigint();

  let total = 0;
  const onFile = (f, c) => {
    total += c;
    if (!quiet) console.log(path.relative(dir, f), c);
  };
  const done = () => {
    const t1 = process.hrtime.bigint();
    const res = {
      mode, limit: mode === 'limit' ? limit : null, files: files.length, total,
      walk_ms: Number(t0 - w0) / 1e6, count_ms: Number(t1 - t0) / 1e6,
    };
    if (json) console.log(JSON.stringify(res));
    else console.log(`TOTAL ${total} (${files.length} files, ${res.count_ms.toFixed(1)} ms, mode ${mode})`);
  };

  if (mode === 'blocking') runBlocking(files, onFile, done);
  else if (mode === 'seq') runSeq(files, onFile, done);
  else if (mode === 'par') runPar(files, onFile, done);
  else if (mode === 'limit') runLimited(files, limit, onFile, done);
  else throw new Error(`unknown mode: ${mode}`);
}

main();
