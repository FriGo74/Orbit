#!/usr/bin/env python3

import os
import json
import argparse
import webbrowser
import concurrent.futures

from core.utils import getNew
from core.utils import ranker
from core.utils import genLocation
from core.getQuark import getQuark
from core.exporter import exporter
from core.prepareGraph import prepareGraph
from core.getTransactions import getTransactions
from core.colors import green, white, red, info, run, end


def crawl(addresses, processed, database, limit):
    threadpool = concurrent.futures.ThreadPoolExecutor(max_workers=10)
    futures = (threadpool.submit(getTransactions, address, processed, database, limit) for address in addresses)
    for i, _ in enumerate(concurrent.futures.as_completed(futures)):
        print('%s Progress: %i/%i        ' % (info, i + 1, len(addresses)), end='\r')


def main():
    parse = argparse.ArgumentParser()
    parse.add_argument('-s', '--seeds', help='target blockchain address(es)', dest='seeds')
    parse.add_argument('-o', '--output', help='output file to save raw JSON data', dest='output')
    parse.add_argument('-d', '--depth', help='depth of crawling', dest='depth', type=int, default=3)
    parse.add_argument('-t', '--top', help='number of addresses to crawl from results', dest='top', type=int, default=20)
    parse.add_argument('-l', '--limit', help='maximum number of addresses to fetch from one address', dest='limit', type=int, default=100)
    args = parse.parse_args()

    top = args.top
    depth = args.depth
    limit = args.limit
    output = args.output

    print('''%s
  __
 |  |  _ |  ' _|_
 |__| |  |) |  |  %sv2.0
%s''' % (green, white, end))

    if not args.seeds:
        print('%s No target address provided. Use -s/--seeds <address[,address...]>.' % red)
        return

    database = {}
    processed = set()

    seeds = args.seeds.split(',')

    for seed in seeds:
        database[seed] = {}

    getQuark()

    try:
        for i in range(depth):
            print('%s Crawling level %i' % (run, i + 1))
            database = ranker(database, top + 1)
            toBeProcessed = getNew(database, processed)
            print('%s %i addresses to crawl' % (info, len(toBeProcessed)))
            crawl(toBeProcessed, processed, database, limit)
    except KeyboardInterrupt:
        pass

    database = ranker(database, top)

    jsoned = {'edges': [], 'nodes': []}
    num = 0
    doneNodes = []
    doneEdges = []
    for node in database:
        x, y = genLocation()
        size = len(database[node])
        if size > 20:
            size = 20
        if node not in doneNodes:
            doneNodes.append(node)
            jsoned['nodes'].append({'label': node, 'x': x, 'y': y, 'id': 'id=' + node, 'size': size})
        for childNode in database[node]:
            uniqueSize = database[node][childNode]
            if uniqueSize > 20:
                uniqueSize = 20
            x, y = genLocation()
            if childNode not in doneNodes:
                doneNodes.append(childNode)
                jsoned['nodes'].append({'label': childNode, 'x': x, 'y': y, 'id': 'id=' + childNode, 'size': uniqueSize})
            if (node + ':' + childNode or childNode + ':' + node) not in doneEdges:
                doneEdges.extend([(node + ':' + childNode), (childNode + ':' + node)])
                jsoned['edges'].append({'source': 'id=' + childNode, 'target': 'id=' + node, 'id': num, "size": uniqueSize / 3 if uniqueSize > 3 else uniqueSize})
            num += 1

    print('%s Total wallets:%i' % (info, len(jsoned['nodes'])))
    print('%s Total connections:%i' % (info, len(jsoned['edges'])))

    render = json.dumps(jsoned).replace(' ', '').replace('\'', '"')

    prepareGraph('%s.json' % seeds[0], render)
    webbrowser.open('file://' + os.getcwd() + '/quark.html')

    if output:
        data = exporter(output, jsoned)
        new = open(output, 'w+')
        new.write(data)
        new.close()


if __name__ == '__main__':
    main()
