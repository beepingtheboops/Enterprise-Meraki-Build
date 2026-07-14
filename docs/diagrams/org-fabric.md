```mermaid
flowchart TB
    INET(("Internet<br/>eBGP edges"))
    subgraph FABRIC["AutoVPN fabric &bull; iBGP AS 65000"]
        DC2["DC2<br/>Ashburn Secondary DC / DR<br/>MX250 HUB"]
        HQ1["HQ1<br/>Seattle HQ + Primary DC<br/>MX450 HUB"]
    end
    INET -- eBGP --> DC2
    INET -- eBGP --> HQ1
    DC2 <-. iBGP .-> HQ1
    BR1["BR1<br/>Chicago Regional Office<br/>MX95"]
    BR1 == AutoVPN ==> DC2
    BR1 == AutoVPN ==> HQ1
    BR2["BR2<br/>Austin Branch<br/>MX85"]
    BR2 == AutoVPN ==> DC2
    BR2 == AutoVPN ==> HQ1
    WH1["WH1<br/>Reno Distribution Warehouse<br/>MX75"]
    WH1 == AutoVPN ==> DC2
    WH1 == AutoVPN ==> HQ1
    DC2_DCF[("DC_FABRIC_DR<br/>server-leaf fabric")]
    DC2 -- eBGP --> DC2_DCF
    HQ1_DCF[("DC_FABRIC_HQ<br/>server-leaf fabric")]
    HQ1 -- eBGP --> HQ1_DCF
    classDef hub fill:#0b7285,stroke:#083f4d,color:#fff;
    classDef spoke fill:#1c7ed6,stroke:#0b4884,color:#fff;
    class DC2 hub;
    class HQ1 hub;
    class BR1 spoke;
    class BR2 spoke;
    class WH1 spoke;
```
