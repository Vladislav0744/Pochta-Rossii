# UML-диаграммы

## 1. Диаграмма классов

```mermaid
classDiagram
    class Posylka {
        +string treker
        +string otpravitel
        +string poluchatel
        +float ves
        +int izOtdela
        +int vOtdel
        +int seychasGde
        +int ostalosDney
        +proshloDney(dn) void
        +dostavlena() bool
    }

    class Otdel {
        +int nomer
        +float x
        +float y
        +string nazvanie
        +list spisok
        +polozhit(p) void
        +zabrat(tr) bool
        +nayti(tr) Posylka
        +ochistit() void
    }

    class Holder {
        -list otdeli
        -list vsePosylki
        -float speed
        -RLock lock
        +getSpeed() float
        +setSpeed(value) void
        +proveritDublikatOtdela(id) bool
        +proveritSuschestvuetOtdel(id) bool
        +dobavitOtdel(o) void
        +naytiOtdel(id) Otdel
        +udalitOtdel(id) bool
        +rasstoyanie(a, b) float
        +dobavitPosylku(p) void
        +naytiPosylku(tr) Posylka
        +vydat(tr, fio) bool
        +proknutVremya(dney) void
        +chtoEdetVOtdel(id) list
        +sohranit(officesFile, parcelsFile) bool
        +zagruzit(officesFile, parcelsFile) bool
    }

    class Server {
        +Holder holder
        +RLock dispatchLock
        +handleClient(conn, addr) void
        +dispatch(msg) dict
        +start() void
    }

    class Client {
        +main() void
        +pokazatMenu() void
        +printResponse(resp) void
        +prokrutka(sock) void
        +izmenitSkorost(sock) void
        +zaprositSkorost(sock) float
    }

    class Protocol {
        +int HEADER SIZE
        +int MAX MESSAGE SIZE
        +sendMessage(sock, obj) void
        +recvMessage(sock) dict
        +recvExact(sock, n) bytes
    }

    class LoggingSetup {
        +setupLogger(name) Logger
    }

    class ModelsFunctions {
        +skolkoDney(km, kmDen) int
        +rasst(x1, y1, x2, y2) float
    }

    Holder o-- Otdel : содержит
    Holder o-- Posylka : управляет
    Otdel o-- Posylka : spisok
    ModelsFunctions ..> Posylka : использует
    ModelsFunctions ..> Otdel : использует
    Server ..> Holder : использует
    Server ..> Posylka : создает
    Server ..> Otdel : создает
    Server ..> Protocol : отправка и прием
    Server ..> LoggingSetup : логирование
    Client ..> Protocol : отправка и прием
    Client ..> Server : TCP и JSON
```

---

## 2. Диаграмма последовательности

```mermaid
sequenceDiagram
    actor User as Пользователь
    participant Client as client.py
    participant Server as server.py
    participant Holder as Holder
    participant Otdel as Otdel и Posylka

    User->>Client: выбрать Добавить посылку
    Client->>Server: sendMessage add parcel
    activate Server
    Server->>Server: dispatch msg
    Server->>Holder: проверка отделений и дубликата
    activate Holder
    Holder-->>Server: проверки пройдены
    deactivate Holder
    Server->>Holder: dobavitPosylku Posylka
    activate Holder
    Holder->>Otdel: polozhit p
    deactivate Holder
    Server-->>Client: ok true, Посылка добавлена
    deactivate Server

    User->>Client: выбрать Проматать время
    Client->>Server: sendMessage advance time
    activate Server
    Server->>Holder: proknutVremya N
    activate Holder
    Holder->>Otdel: пересчет дней, ochistit, polozhit
    Holder-->>Server: готово
    deactivate Holder
    Server-->>Client: ok true, Прошло N дней
    deactivate Server

    User->>Client: выбрать Найти посылку
    Client->>Server: sendMessage find parcel
    activate Server
    Server->>Holder: naytiPosylku tr
    activate Holder
    Holder-->>Server: Posylka
    deactivate Holder
    Server-->>Client: ok true, parcel
    deactivate Server
    Client-->>User: печатает статус посылки
```

---
