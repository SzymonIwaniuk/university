#!/bin/sh
# Uruchamia przykłady z rozdziału Wstęp i zapisuje wyjścia do logs/.
set -e
cd "$(dirname "$0")/.."
mkdir -p logs
: > logs/no_wait.txt
for i in 1 2 3 4 5 6; do
  echo "--- uruchomienie $i" >> logs/no_wait.txt
  node src/demo/no_wait.js >> logs/no_wait.txt
done
for d in callbacks execute promises async_await; do
  : > logs/$d.txt
  for i in 1 2; do
    echo "--- uruchomienie $i" >> logs/$d.txt
    node src/demo/$d.js >> logs/$d.txt
  done
done
node src/demo/event_loop_order.js > logs/event_loop_order.txt
