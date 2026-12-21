"""Standalone FAQ lesson; the web chat continues to RAG when no FAQ is accepted."""
import argparse
from pathlib import Path
import sys
import time

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from actfrist.base.config import runtime_config
from actfrist.base.logger import configure_logging
from actfrist.mysql_qa.cache.redis_client import RetrievalCache
from actfrist.retrieval import Retrieval
from actfrist.storage import Storage


def main(argv=None):
    parser = argparse.ArgumentParser(description='ActFrist MySQL FAQ 查询')
    parser.add_argument('--question', help='查询一次后退出；不传时进入交互模式')
    parser.add_argument('--subject', help='限定学科，例如 python、java 或 ai')
    parser.add_argument('--material-id', action='append', default=[], help='限定资料，可重复传入')
    args = parser.parse_args(argv)
    config = runtime_config()
    configure_logging(config.app_data_dir)
    storage = Storage(config.app_data_dir, config=config)
    cache = RetrievalCache(config.redis_url, namespace=config.mysql_database)
    retrieval = Retrieval(storage, lambda: None, cache=cache)

    def ask(question):
        started = time.perf_counter()
        hit = retrieval.search_faq(question, args.subject, args.material_id)
        if hit:
            print('匹配问题:', hit['question'])
            print('Softmax:', f"{hit['confidence']:.6f}")
            print('缓存命中:', hit['cache_hit'])
            print('答案:', hit['answer'])
            print('引用分块:', hit['chunk_id'])
        else:
            print('FAQ 未找到达标答案；网页问答将继续进入 RAG。')
        print('耗时:', f'{time.perf_counter() - started:.3f} 秒')

    try:
        if args.question is not None:
            ask(args.question)
        else:
            print('ActFrist MySQL FAQ 查询，输入 exit 退出。')
            while True:
                question = input('\n问题: ').strip()
                if question.lower() in {'exit', 'quit'}:
                    break
                if question:
                    ask(question)
    except (EOFError, KeyboardInterrupt):
        print('\n已退出。')
    finally:
        # SQL connections are closed by Storage after every transaction.
        cache.client.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
