#!/usr/bin/env python3
"""Ассемблер для учебной виртуальной машины (Вариант №22).

Этапы 1–2:
- Читает исходную программу в формате CSV.
- Строит промежуточное представление (список Instruction).
- Преобразует его в машинный код и сохраняет в бинарный файл.
- В режиме тестирования выводит промежуточное представление и байты.

Формат кодирования команд для варианта 22:

    word = A | (B << 3)

Команда занимает 4 или 5 байт (little-endian), в зависимости от типа.
A хранится в младших 3 битах, поле B — в последующих битах.
"""

import argparse
import csv
from dataclasses import dataclass
from typing import List


@dataclass
class Instruction:
    """Промежуточное представление одной команды УВМ."""
    mnemonic: str
    A: int
    B: int
    size: int  # размер команды в байтах

    def to_dict(self):
        return {"mnemonic": self.mnemonic, "A": self.A, "B": self.B, "size": self.size}


# Таблица сопоставления мнемоники и параметров команды
MNEMONICS = {
    "LOAD_CONST": {"A": 4, "size": 5},  # загрузка константы
    "LOAD_MEM":   {"A": 5, "size": 4},  # чтение из памяти
    "STORE_MEM":  {"A": 0, "size": 4},  # запись в память
    "MOD":        {"A": 6, "size": 4},  # взятие остатка
}


def parse_csv(source_path: str) -> List[Instruction]:
    """Разбор CSV-файла в список Instruction.

    Формат строки:
        МНЕМОНИКА, B

    Допускаются комментарии: строки, начинающиеся с '#'.
    """
    instructions: List[Instruction] = []

    with open(source_path, encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row:
                continue

            first = row[0].strip()
            # Пустые строки и комментарии пропускаем
            if not first or first.startswith("#"):
                continue

            mnemonic = first.upper()
            if mnemonic not in MNEMONICS:
                raise ValueError(f"Неизвестная команда: {mnemonic}")

            if len(row) < 2:
                raise ValueError(f"Нет операнда B в строке: {row}")

            b_str = row[1].strip()
            # Можно писать как десятичное число или в hex-формате 0x...
            if b_str.startswith("0x") or b_str.startswith("0X"):
                B = int(b_str, 16)
            else:
                B = int(b_str)

            meta = MNEMONICS[mnemonic]
            inst = Instruction(
                mnemonic=mnemonic,
                A=meta["A"],
                B=B,
                size=meta["size"],
            )
            instructions.append(inst)

    return instructions


def encode_instruction(inst: Instruction) -> bytes:
    """Кодирование инструкции в машинный код.

    По спецификации варианта 22:
        - A занимает биты 0–2.
        - Поле B занимает биты, начиная с бита 3.
        - Итоговое значение word записывается в little-endian.

    Для команд:
        LOAD_CONST: 5 байт
        LOAD_MEM, STORE_MEM, MOD: 4 байта
    """
    A = inst.A & 0b111  # защищаемся от лишних бит
    B = inst.B
    if B < 0:
        raise ValueError(f"Поле B не может быть отрицательным (получено {B})")

    word = A | (B << 3)
    return word.to_bytes(inst.size, byteorder="little", signed=False)


def assemble(instructions: List[Instruction]) -> bytes:
    """Ассемблирует список инструкций в последовательность байт."""
    parts = []
    for inst in instructions:
        parts.append(encode_instruction(inst))
    return b"".join(parts)


def print_intermediate(instructions: List[Instruction]) -> None:
    """Печать промежуточного представления (Этап 1, режим тестирования)."""
    print("Промежуточное представление программы:")
    for i, inst in enumerate(instructions):
        print(f"{i:03}: {inst.to_dict()}")
    print()


def print_machine_bytes(machine: bytes) -> None:
    """Вывод байтов машинного кода (Этап 2, режим тестирования)."""
    hex_bytes = ", ".join(f"0x{b:02X}" for b in machine)
    print("Машинный код (байты):")
    print(hex_bytes)
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Ассемблер для УВМ (вариант 22, формат CSV исходников)."
    )
    parser.add_argument(
        "--input", "-i", required=True,
        help="Путь к исходному CSV-файлу с программой.",
    )
    parser.add_argument(
        "--output", "-o", required=True,
        help="Путь к двоичному файлу-результату.",
    )
    parser.add_argument(
        "--test", action="store_true",
        help="Режим тестирования: печать промежуточного представления и машинных байтов.",
    )

    args = parser.parse_args()

    # Этап 1: разбор CSV -> промежуточное представление
    instructions = parse_csv(args.input)

    if args.test:
        print_intermediate(instructions)

    # Этап 2: формирование машинного кода
    machine = assemble(instructions)

    # Запись результата в бинарный файл
    with open(args.output, "wb") as f:
        f.write(machine)

    # Вывод размера двоичного файла
    print(f"Размер двоичного файла: {len(machine)} байт(а)")

    if args.test:
        print_machine_bytes(machine)


if __name__ == "__main__":
    main()
