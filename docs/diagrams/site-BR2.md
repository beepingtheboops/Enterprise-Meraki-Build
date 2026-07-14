```mermaid
flowchart TB
    WAN(("WAN / SD-WAN"))
    MX["BR2-EDGE<br/>MX85"]
    WAN --> MX
    %% branch: MX is the L3 gateway
    BR2_ACC_1["BR2-ACC-1<br/>MS130-48 x2<br/>MDF"]
    MX --> BR2_ACC_1
    AP(["Wireless: 12 AP (CW/MR)"])
    MX -.-> AP
    MT(["MT sensors x6"])
    MX -.-> MT
    MV(["MV cameras x8"])
    MX -.-> MV
    classDef edge fill:#0b7285,stroke:#083f4d,color:#fff;
    class MX edge;
```
