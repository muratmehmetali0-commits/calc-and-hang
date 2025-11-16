from __future__ import annotations
import random
import json
import os
import math
from typing import List, Dict, Optional, Set, Tuple

try:
    import colorama
    from colorama import Fore, Style
    colorama.init(autoreset=True)
except Exception:
    class _C:
        def __getattr__(self, name):
            return ""
    Fore = Style = _C()

SCORES_FILE = "scores.json"
MAX_ERRORS = 6
TOP_N = 5
TOLERANCE = 1e-6

HANGMAN_STAGES = [
    r"""
     +---+
     |   |
         |
         |
         |
         |
    =========
    """,
    r"""
     +---+
     |   |
     O   |
         |
         |
         |
    =========
    """,
    r"""
     +---+
     |   |
     O   |
     |   |
         |
         |
    =========
    """,
    r"""
     +---+
     |   |
     O   |
    /|   |
         |
         |
    =========
    """,
    r"""
     +---+
     |   |
     O   |
    /|\  |
         |
         |
    =========
    """,
    r"""
     +---+
     |   |
     O   |
    /|\  |
    /    |
         |
    =========
    """,
    r"""
     +---+
     |   |
     O   |
    /|\  |
    / \  |
         |
    =========
    """
]

WORDS: Dict[str, List[str]] = {
    "Meyve": ["elma", "armut", "muz", "kiraz", "çilek"],
    "Hayvan": ["kedi", "köpek", "aslan", "fil", "tavşan"],
    "Teknoloji": ["bilgisayar", "yazılım", "robot", "internet", "klavye"],
    "Taşıt": ["araba", "uçak", "gemi", "helikopter", "kamyon", "tren", "bisiklet"]
}

POINTS = {
    "correct_letter": 10,
    "wrong_letter": -5,
    "correct_calc": 15,
    "wrong_calc": -10,
    "hint_cost": -1,
    "win": 50,
    "lose": -20
}

def load_scores() -> List[Dict]:

    if not os.path.exists(SCORES_FILE):
        return []
    try:
        with open(SCORES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
    except Exception:

        return []
    return []


def save_scores(scores: List[Dict]) -> None:

    try:
        with open(SCORES_FILE, "w", encoding="utf-8") as f:
            json.dump(scores, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(Fore.RED + "Skor kaydetme hatası:", e)


def add_score(name: str, score: int, word: str) -> None:

    scores = load_scores()
    entry = {"name": (name.strip() or "Anon"), "score": int(score), "word": word}
    scores.append(entry)
    scores.sort(key=lambda x: x.get("score", 0), reverse=True)
    scores = scores[:TOP_N]
    save_scores(scores)

def clear_console() -> None:

    os.system("cls" if os.name == "nt" else "clear")


def print_header() -> None:

    clear_console()
    print(Fore.CYAN + "===== Calc & Hang — İşlem Yap, Harfi Kurtar =====\n" + Style.RESET_ALL)


def choose_word() -> Tuple[str, str]:

    category = random.choice(list(WORDS.keys()))
    word = random.choice(WORDS[category]).lower()
    return category, word


def display_state(masked: List[str], guessed: Set[str], errors: int, bonus: int, used_ops: Set[str], category_hint: Optional[str]) -> None:

    idx = min(errors, len(HANGMAN_STAGES) - 1)
    print(Fore.YELLOW + HANGMAN_STAGES[idx])
    print(Fore.GREEN + "Kelime: " + " ".join(masked))
    print(Fore.MAGENTA + f"Tahmin edilen harfler: {', '.join(sorted(guessed)) if guessed else '-'}")
    print(Fore.RED + f"Kalan hata hakkı: {MAX_ERRORS - errors}")
    print(Fore.BLUE + f"Bonus puanı: {bonus}")
    if used_ops:
        print(Fore.CYAN + f"Kullanılmış işlemler: {', '.join(sorted(used_ops))}")
    if category_hint:
        print(Fore.CYAN + f"Kategori (ipucu): {category_hint}")
    print("\nSeçenekler:")
    print("1 - Harf tahmini")
    print("2 - İşlem çöz (doğru-> +1 bonus + rastgele harf, yanlış-> hata+1)")
    print("3 - İpucu (1 bonus ile kategori gösterilir)")
    print("q - Çıkış")


def reveal_random_letter(word: str, masked: List[str], guessed: Set[str]) -> Optional[str]:

    hidden_indices = [i for i, ch in enumerate(masked) if ch == "_"]
    if not hidden_indices:
        return None
    i = random.choice(hidden_indices)
    masked[i] = word[i]
    guessed.add(word[i])
    return word[i]

def parse_operation(op_raw: str) -> Optional[str]:

    if not op_raw:
        return None
    s = op_raw.strip().lower()
    mapping = {
        '+': '+', 'toplama': '+', 'add': '+', 'plus': '+',
        '-': '-', 'çıkarma': '-', 'cikarma': '-', 'subtract': '-',
        '*': '*', 'çarpma': '*', 'carpma': '*', 'x': '*', 'times': '*',
        '/': '/', 'bölme': '/', 'bolme': '/', 'divide': '/'
    }
    return mapping.get(s)


def solve_operation(used_ops: Set[str]) -> Tuple[Optional[bool], Optional[str], Optional[int]]:

    print(Fore.CYAN + "\nİşlem türünü seçin (+ - * / veya toplama/çıkarma/çarpma/bölme) veya 'iptal'")
    op_raw = input("İşlem: ").strip()
    if not op_raw:
        print(Fore.YELLOW + "İşlem iptal edildi.")
        return None, "iptal", None
    if op_raw.lower() == "iptal":
        print(Fore.YELLOW + "İşlem iptal edildi.")
        return None, "iptal", None

    op = parse_operation(op_raw)
    if op is None:
        print(Fore.RED + "Geçersiz işlem türü.")
        return None, "invalid_op", None
    if op in used_ops:
        print(Fore.YELLOW + "Bu işlem türü zaten kullanıldı. Başka bir işlem seçin.")
        return None, "used_op", None


    try:
        a_raw = input("1. sayı: ").strip()
        if a_raw.lower() == "iptal":
            print(Fore.YELLOW + "İşlem iptal edildi.")
            return None, "iptal", None
        a = float(a_raw)

        b_raw = input("2. sayı: ").strip()
        if b_raw.lower() == "iptal":
            print(Fore.YELLOW + "İşlem iptal edildi.")
            return None, "iptal", None
        b = float(b_raw)
    except ValueError:
        print(Fore.RED + "Sayı okunamadı. Lütfen numerik bir değer girin.")
        return None, "invalid_number", None


    if op == "/" and math.isclose(b, 0.0, abs_tol=1e-12):
        print(Fore.RED + "Bölen 0 olamaz! Hata sayısı artar.")
        used_ops.add(op)
        return False, "div_by_zero", POINTS["wrong_calc"]


    if op == "+":
        expected = a + b
    elif op == "-":
        expected = a - b
    elif op == "*":
        expected = a * b
    else:
        expected = a / b

    try:
        ans_raw = input("İşlem sonucu: ").strip()
        if ans_raw.lower() == "iptal":
            print(Fore.YELLOW + "İşlem iptal edildi.")
            return None, "iptal", None
        ans = float(ans_raw)
    except ValueError:
        print(Fore.RED + "Girilen sonuç sayısal değil.")
        return None, "invalid_answer", None

    used_ops.add(op)

    if math.isclose(ans, expected, rel_tol=0.0, abs_tol=TOLERANCE):
        return True, "correct", POINTS["correct_calc"]
    else:
        return False, "wrong", POINTS["wrong_calc"]


def play() -> None:
    print_header()
    name = input("Oyuncu adınızı girin: ").strip() or "Anon"

    category, word = choose_word()
    masked = ["_" for _ in word]
    guessed: Set[str] = set()
    used_ops: Set[str] = set()

    errors = 0
    bonus = 0
    category_hint: Optional[str] = None

    actions: List[Tuple[str, int]] = []

    while errors < MAX_ERRORS and "_" in masked:
        display_state(masked, guessed, errors, bonus, used_ops, category_hint)
        choice = input("Seçim: ").strip().lower()

        if choice == "q":
            print(Fore.YELLOW + "Oyun sonlandırıldı. Çıkılıyor.")
            return

        if choice == "1":
            letter = input("Tahmin etmek istediğiniz harf: ").strip().lower()
            if len(letter) != 1 or not letter.isalpha():
                print(Fore.RED + "Lütfen tek bir alfabetik karakter girin.")
                continue
            if letter in guessed:
                print(Fore.YELLOW + "Bu harfi zaten tahmin ettiniz; hata sayısı değişmez.")
                continue

            guessed.add(letter)
            if letter in word:
                for i, ch in enumerate(word):
                    if ch == letter:
                        masked[i] = letter
                actions.append(("correct_letter", POINTS["correct_letter"]))
                print(Fore.GREEN + f"Doğru! +{POINTS['correct_letter']} puan.")
            else:
                errors += 1
                actions.append(("wrong_letter", POINTS["wrong_letter"]))
                print(Fore.RED + f"Yanlış harf. Hata +1. {abs(POINTS['wrong_letter'])} puan kaybettiniz.")
            continue

        if choice == "2":
            res, msg, pts = solve_operation(used_ops)
            if msg == "iptal" or res is None and msg in ("invalid_op", "used_op", "invalid_number", "invalid_answer"):
                continue
            if res is True:
                bonus += 1
                actions.append(("correct_calc", pts if pts is not None else POINTS["correct_calc"]))
                opened = reveal_random_letter(word, masked, guessed)
                if opened:
                    print(Fore.GREEN + f"Doğru işlem! +{POINTS['correct_calc']} puan, +1 bonus. '{opened}' harfi açıldı.")
                else:
                    print(Fore.GREEN + f"Doğru işlem! +{POINTS['correct_calc']} puan, +1 bonus.")
                continue
            else:
                errors += 1
                actions.append(("wrong_calc", pts if pts is not None else POINTS["wrong_calc"]))
                print(Fore.RED + f"Yanlış işlem. Hata +1. {abs(POINTS['wrong_calc'])} puan kaybettiniz.")
                continue

        if choice == "3":
            if bonus >= 1:
                bonus -= 1
                category_hint = category
                actions.append(("hint", POINTS["hint_cost"]))
                print(Fore.CYAN + f"İpucu: Kategori = {category}")
            else:
                print(Fore.YELLOW + "Yeterli bonus puanınız yok (1 bonus gerekli).")
            continue

        print(Fore.RED + "Geçersiz seçim. Lütfen 1, 2, 3 veya q girin.")

    total = sum(p for _, p in actions)
    print("\n" + "=" * 40)
    if "_" not in masked:
        print(Fore.GREEN + f"Tebrikler! Kelime: {word}")
        total += POINTS["win"]
        print(Fore.YELLOW + f"Kazandığınız için +{POINTS['win']} puan eklendi.")
    else:
        print(Fore.RED + f"Kaybettiniz! Doğru kelime: {word}")
        total += POINTS["lose"]
        print(Fore.YELLOW + f"Kaybetme cezası uygulandı: {POINTS['lose']} puan.")

    print(Fore.MAGENTA + f"Toplam puanınız: {total}")
    add_score(name, total, word)

    print(Fore.CYAN + "\nEn yüksek skorlar:")
    scores = load_scores()
    if not scores:
        print("- Henüz kayıtlı skor yok -")
    else:
        for i, s in enumerate(scores, 1):
            print(f"{i}. {s.get('name')} - {s.get('score')} (Kelime: {s.get('word')})")


if __name__ == "__main__":
    try:
        play()
    except KeyboardInterrupt:
        print("\nOyun iptal edildi. Güle güle!")
    except Exception as e:
        print("Beklenmeyen bir hata oluştu:", e)
