import asyncio
import re
import time
from googletrans import Translator, LANGUAGES, LANGCODES

def CodeLang(lang: str):

    if not lang or not lang.strip():
        raise ValueError("Порожній параметр lang")

    s = lang.strip().lower()

    if s in LANGUAGES:
        return s, LANGUAGES[s]

    if s in LANGCODES:
        code = LANGCODES[s]
        name = LANGUAGES.get(code, s)
        return code, name

    raise ValueError(f"Невідома мова/код: {lang}")

async def LangDetect(txt: str):

    try:
        async with Translator() as tr:
            det = await tr.detect(txt)
        return det.lang, float(det.confidence)
    except Exception:
        return "unknown", 0.0

async def TransLate(txt: str, lang: str):
   
    if not txt or not txt.strip():
        return "Помилка: порожній текст."

    try:
        dest_code, _ = CodeLang(lang)
        async with Translator() as tr:
            res = await tr.translate(txt, dest=dest_code)
        return res.text
    except Exception as e:
        return f"Помилка перекладу: {type(e).__name__}: {e}"

def split_sentences(text: str):
    
    text = re.sub(r"\s+", " ", text.strip())
    if not text:
        return []
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text) if s.strip()]

async def run_sequential(TxtList, target_lang):
    
    t0 = time.perf_counter()

    detects = []
    translations = []

    for s in TxtList:
        code, conf = await LangDetect(s)
        detects.append((code, conf))
        tr = await TransLate(s, target_lang)
        translations.append(tr)

    dt = time.perf_counter() - t0
    return detects, translations, dt

async def run_async_required(TxtList, target_lang):
   
    t0 = time.perf_counter()

    async def one_sentence(s):
        (code, conf), tr = await asyncio.gather(
            LangDetect(s),
            TransLate(s, target_lang)
        )
        return (code, conf), tr

    results = await asyncio.gather(*[one_sentence(s) for s in TxtList])

    detects = [r[0] for r in results]
    translations = [r[1] for r in results]

    dt = time.perf_counter() - t0
    return detects, translations, dt


async def main():
    filename = "variant4.txt"
    target_lang = "French"  

    try:
        with open(filename, "r", encoding="utf-8") as f:
            text = f.read()
        print(f"Ім'я файлу: {filename}")
    except Exception as e:
        print(f"Помилка читання файлу '{filename}': {type(e).__name__}: {e}")
        return

    print(f"Кількість символів: {len(text)}")

    TxtList = split_sentences(text)
    print(f"Кількість речень: {len(TxtList)}")

    orig_code, orig_conf = await LangDetect(text)
    orig_name = LANGUAGES.get(orig_code, "unknown")

    print("\nОригінальний текст")
    print(f"Мова: {orig_name}")
    print(f"Код: {orig_code}")
    print(f"Confidence: {orig_conf}")
    print("\nТекст:")
    print(text)

    dest_code, dest_name = CodeLang(target_lang)
    print("\nМова перекладу (варіант)")
    print(f"Мова: {dest_name}")
    print(f"Код: {dest_code}")

    det1, tr1, t1 = await run_sequential(TxtList, target_lang)
    full_tr1 = " ".join(tr1)

    print("\nПереклад (без асинхронності)")
    print(full_tr1 if full_tr1 else "Переклад не отримано.")
    print(f"\nЧас (визначення мови + переклад) 3.4.1: {t1:.4f} c")

    det2, tr2, t2 = await run_async_required(TxtList, target_lang)
    full_tr2 = " ".join(tr2)

    print("\nПереклад (асинхронно)")
    print(full_tr2 if full_tr2 else "Переклад не отримано.")
    print(f"\nЧас (визначення мови + переклад) 3.4.2: {t2:.4f} c")


if __name__ == "__main__":
    asyncio.run(main())