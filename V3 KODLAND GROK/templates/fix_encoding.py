import sys
import os

try:
    import ftfy
except ImportError:
    print("Установи ftfy: pip install ftfy")
    sys.exit(1)


def fix_file(filepath):
    """Исправляет кракозябры в файле"""
    print(f"Обрабатываю: {filepath}")
    
    # Читаем
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Бэкап
    backup_path = filepath + '.backup'
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"  Бэкап: {backup_path}")
    
    # Исправляем через ftfy
    fixed = ftfy.fix_text(content)
    
    # Сохраняем
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(fixed)
    
    print("  Готово!")
    return True


def main():
    if len(sys.argv) < 2:
        print("Использование: python fix_encoding.py <файл1.html> [файл2.html]")
        print("\nСначала установи: pip install ftfy")
        sys.exit(1)
    
    print("=" * 50)
    print("Исправление кракозябр (ftfy)")
    print("=" * 50)
    
    for filepath in sys.argv[1:]:
        if os.path.exists(filepath):
            fix_file(filepath)
        else:
            print(f"Файл не найден: {filepath}")
    
    print("=" * 50)
    print("Готово! Бэкапы сохранены: *.backup")


if __name__ == '__main__':
    main()