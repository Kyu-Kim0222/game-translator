"""FR-15: 모드팩 문장을 백그라운드에서 미리 번역한다. 중간에 멈춰도 다음에 이어서 한다."""
from concurrent.futures import ThreadPoolExecutor

from src import cache, translator
from src.modpack import normalize, read_english


def pretranslate(instance, profile, on_progress, stop):
    """on_progress(끝낸 수, 전체 수)를 수시로 부른다. stop(threading.Event)이 켜지면 멈춘다.
    돌려주는 값: (이번에 번역한 수, 전체 문장 수)"""
    texts = read_english(instance)
    done = cache.pretranslated_norms()
    todo = [t for t in texts if normalize(t) not in done]
    finished = len(texts) - len(todo)
    on_progress(finished, len(texts))

    def work(text):
        if stop.is_set():
            return False
        ko = translator.translate(text, profile)
        if ko:  # 번역이 이상해서 버린 것(빈 문자열)은 저장하지 않는다 → 게임 중에 다시 번역
            cache.save_pretranslation(text, ko)
        return True

    count = 0
    with ThreadPoolExecutor(4) as pool:  # 4개를 동시에 번역 (그래픽카드가 한꺼번에 처리)
        for ok in pool.map(work, todo):
            if ok:
                count += 1
                if count % 20 == 0 or count == len(todo):
                    on_progress(finished + count, len(texts))
    return count, len(texts)
