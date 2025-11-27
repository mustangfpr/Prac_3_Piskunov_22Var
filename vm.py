#!/usr/bin/env python3
"""Интерпретатор учебной виртуальной машины (Вариант №22).

Этапы 3–4:
- Читает бинарный файл с машинным кодом.
- Декодирует его в последовательность команд.
- Выполняет инструкции, изменяя память и регистр-аккумулятор.
- Сохраняет дамп памяти в формате XML.

Поддерживаемые команды:
    LOAD_CONST (A = 4, размер 5 байт)
    LOAD_MEM   (A = 5, размер 4 байта)
    STORE_MEM  (A = 0, размер 4 байта)
    MOD        (A = 6, размер 4 байта): mem[B] = mem[B] % ACC
"""

import argparse
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import List


@dataclass
class DecodedInstruction:
    """Декодированная команда (промежуточное представление для интерпретатора)."""
    mnemonic: str
    B: int
    size: int


# Таблица из кода операции A -> (мнемоника, размер команды в байтах)
OPCODES = {
    4: ("LOAD_CONST", 5),
    5: ("LOAD_MEM",   4),
    0: ("STORE_MEM",  4),
    6: ("MOD",        4),
}


def decode_program(binary: bytes) -> List[DecodedInstruction]:
    """Декодирование бинарной программы в список команд.

    Для каждой команды:
    - читаем первый байт, выделяем младшие 3 бита (A),
    - по A определяем размер команды,
    - считываем соответствующее количество байт и восстанавливаем word,
    - вычисляем B = word >> 3.
    """
    instructions: List[DecodedInstruction] = []

    i = 0
    n = len(binary)
    while i < n:
        first_byte = binary[i]
        A = first_byte & 0b111
        if A not in OPCODES:
            raise ValueError(f"Неизвестный opcode A={A} в позиции {i}")

        mnemonic, size = OPCODES[A]
        if i + size > n:
            raise ValueError("Неполная команда в конце бинарного файла")

        chunk = binary[i : i + size]
        word = int.from_bytes(chunk, byteorder="little", signed=False)
        B = word >> 3

        instructions.append(DecodedInstruction(mnemonic=mnemonic, B=B, size=size))
        i += size

    return instructions


class VirtualMachine:
    """Простая модель УВМ с одной объединённой памятью и регистром-аккумулятором."""

    def __init__(self, mem_size: int = 1024):
        self.memory = [0] * mem_size  # объединённая память команд и данных
        self.acc = 0                  # регистр-аккумулятор

    def run(self, program: List[DecodedInstruction]) -> None:
        """Последовательное выполнение команд программы."""
        pc = 0
        while pc < len(program):
            inst = program[pc]
            B = inst.B

            if B < 0 or B >= len(self.memory):
                raise IndexError(f"Адрес вне диапазона памяти: {B}")

            if inst.mnemonic == "LOAD_CONST":
                # ACC = B
                self.acc = B

            elif inst.mnemonic == "LOAD_MEM":
                # ACC = mem[B]
                self.acc = self.memory[B]

            elif inst.mnemonic == "STORE_MEM":
                # mem[B] = ACC
                self.memory[B] = self.acc

            elif inst.mnemonic == "MOD":
                # mem[B] = mem[B] % ACC
                if self.acc == 0:
                    raise ZeroDivisionError(
                        f"Деление на ноль при операции MOD по адресу {B}"
                    )
                self.memory[B] = self.memory[B] % self.acc

            else:
                raise ValueError(f"Неизвестная команда: {inst.mnemonic}")

            pc += 1


def dump_memory_to_xml(memory, start: int, end: int, path: str) -> None:
    """Сохранение диапазона памяти [start, end] в XML-файл.

    Формат:
    <memory_dump>
      <cell address="0">0</cell>
      <cell address="1">5</cell>
      ...
    </memory_dump>
    """
    root = ET.Element("memory_dump")
    for addr in range(start, end + 1):
        cell = ET.SubElement(root, "cell")
        cell.set("address", str(addr))
        cell.text = str(memory[addr])

    tree = ET.ElementTree(root)
    tree.write(path, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(
        description="Интерпретатор УВМ (вариант 22, дамп памяти в XML).",
    )
    parser.add_argument(
        "--bin", required=True,
        help="Путь к бинарному файлу с ассемблированной программой.",
    )
    parser.add_argument(
        "--dump-out", required=True,
        help="Путь к XML-файлу, куда сохранить дамп памяти.",
    )
    parser.add_argument(
        "--dump-from", type=int, required=True,
        help="Начальный адрес памяти для дампа (включительно).",
    )
    parser.add_argument(
        "--dump-to", type=int, required=True,
        help="Конечный адрес памяти для дампа (включительно).",
    )
    parser.add_argument(
        "--mem-size", type=int, default=1024,
        help="Размер объединённой памяти УВМ (по умолчанию 1024).",
    )

    args = parser.parse_args()

    if args.dump_from < 0 or args.dump_to < 0:
        raise ValueError("Адреса для дампа не могут быть отрицательными")

    if args.dump_from > args.dump_to:
        raise ValueError("dump-from не может быть больше dump-to")

    # Читаем бинарный файл
    with open(args.bin, "rb") as f:
        binary = f.read()

    # Декодируем программу
    program = decode_program(binary)

    # Создаём виртуальную машину и выполняем программу
    vm = VirtualMachine(mem_size=args.mem_size)
    vm.run(program)

    # Ограничиваем диапазон дампа допустимым диапазоном памяти
    start = max(0, args.dump_from)
    end = min(args.mem_size - 1, args.dump_to)

    dump_memory_to_xml(vm.memory, start, end, args.dump_out)

    print(
        f"Выполнение завершено. Дамп памяти сохранён в {args.dump_out} (адреса {start}..{end})."
    )


if __name__ == "__main__":
    main()
