# 二手房价可视化系统 — WSL 本地开发环境部署报告

> 生成时间：2026-09-08
> 部署目标：本地 WSL（Ubuntu）开发环境，**全部组件安装在 D 盘**，不占用 C 盘空间。
> **当前状态：全部组件安装完成，后端 6 个接口已冒烟测试通过（HTTP 200），HDFS/MySQL/sshd 服务均可一键启动。**

---

## 一、磁盘布局（关键）

为彻底避免占用 C 盘，已将整个 WSL 发行版从默认 C 盘（`AppData`）**迁移到 D 盘**：

| 项目 | 路径 | 说明 |
|------|------|------|
| WSL 发行版根 (ext4.vhdx) | `D:\wsl\Ubuntu\` | 整个 Linux 根文件系统，落在 D 盘 |
| 备份 tar | `D:\wsl\ubuntu-backup.tar` | 初始导出备份（可删） |
| 运维脚本 | `D:\wsl\scripts\` | start_services / check_env / 各组件安装脚本 |
| 大数据组件 | `/opt/spark`、`/opt/hadoop` | 在 WSL 内（即 D 盘 vhdx） |
| Python 环境 | `/opt/miniconda3/envs/py311` | Miniconda 管理，Python 3.11 |
| HDFS 数据 | `/opt/hadoop-data/` | NameNode/Datanode 数据目录（vhdx 内，即 D 盘） |

> 由于 WSL 根文件系统整体已在 D 盘 vhdx 上，组件即使装在 `/opt`、`/usr` 等目录，实际全部落在 D 盘，不再增长 C 盘。

---

## 二、已安装组件与版本

| 层级 | 组件 | 版本 | 安装方式 | 备注 |
|------|------|------|----------|------|
| 系统 | WSL Ubuntu | 26.04 (resolute) | `wsl --import` 到 D 盘 | 默认用户 `lenovo` |
| 运行时 | OpenJDK | 11.0.32 | apt | Spark/Hadoop 统一 Java 11 |
| 运行时 | Python | 3.11.16 (py311 环境) | Miniconda | **PySpark 3.4 不支持 3.12+，故用 3.11** |
| 采集 | Scrapy | 2.18.0 | pip (py311) | 爬虫框架 |
| 存储 | Hadoop | 3.4.0 | 二进制解压 /opt/hadoop | 伪分布式 HDFS |
| 计算 | Spark | 3.4.4 (bin-hadoop3) | 二进制解压 /opt/spark | PySpark local 模式 |
| 仓库 | MySQL | 8.4.11 (LTS) | apt | 设计文档写 8.0，8.4 为其兼容 LTS |
| 后端依赖 | Node.js | 20.20.2 (LTS) | NodeSource | 前端 Vue3 + ECharts |
| 数据库驱动 | PyMySQL | 2.2.8 | pip (py311) | Python 连 MySQL |
| 后端 JDK | OpenJDK | 17.0.20 | apt | **Spring Boot 3.x 要求 Java 17**（与 Spark 的 Java 11 并存） |
| 构建工具 | Maven | 3.9.12 | apt | Spring Boot 项目构建 |
| 后端框架 | Spring Boot | 3.3.5 | Maven 依赖 | 用户已选定（设计文档二选一） |
| 后端项目 | housing-backend | — | 脚手架 | `/home/lenovo/housing-backend`（WSL 内，D 盘 vhdx） |

> 版本兼容性已锁定验证组合：**Java 11 + Python 3.11 + Spark 3.4.4-bin-hadoop3 + Hadoop 3.4.0 + MySQL 8.4 + Node 20**。

---

## 三、关键配置

### 1. 全局环境变量（`/etc/profile.d/devstack.sh`，登录即生效）
```
JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
SPARK_HOME=/opt/spark
HADOOP_HOME=/opt/hadoop
HADOOP_CONF_DIR=$HADOOP_HOME/etc/hadoop
PYSPARK_PYTHON=/opt/miniconda3/envs/py311/bin/python
PATH 已包含 $JAVA_HOME/bin、$SPARK_HOME/bin、$HADOOP_HOME/bin(sbin)
alias python=python3=py311 解释器
```
`lenovo` 用户的 `~/.bashrc` 已 `source /etc/profile.d/devstack.sh`。

### 2. MySQL 连接信息
```
主机: localhost / 127.0.0.1
库名: housing
用户: housing    密码: housing123
root 无密码（仅 localhost socket）
```

### 3. Hadoop 伪分布式
- `core-site.xml`: `fs.defaultFS = hdfs://localhost:9000`
- `hdfs-site.xml`: 副本数 1，数据目录 `/opt/hadoop-data/{namenode,datanode}`
- 已为 `lenovo` 配置 SSH 免密（rsa），`start-dfs.sh` 可直接启动

---

## 四、启动与校验

### 启动全部服务（MySQL / sshd / HDFS）
```bash
# 在 WSL 内以 root 执行
sudo bash /mnt/d/wsl/scripts/start_services.sh
```

### 校验环境
```bash
bash /mnt/d/wsl/scripts/check_env.sh
```
会逐项打印 Java / Python / Scrapy / PySpark / Hadoop / Spark / MySQL / 各服务运行状态。

### 进入 Python 环境
```bash
/opt/miniconda3/envs/py311/bin/python   # 或 conda activate py311
```

---

## 五、典型数据流验证（装完 Spark/Hadoop 后）
```bash
# 1) 启动 HDFS
sudo bash /mnt/d/wsl/scripts/start_services.sh

# 2) 在 HDFS 建数据目录
/opt/hadoop/bin/hdfs dfs -mkdir -p /user/housing/raw

# 3) 用 py311 跑一个 PySpark 作业
/opt/miniconda3/envs/py311/bin/python <<'PY'
from pyspark.sql import SparkSession
spark = SparkSession.builder.master("local[*]").appName("test").getOrCreate()
df = spark.range(10)
print("PySpark 运行成功, 行数:", df.count())
spark.stop()
PY
```

---

## 六、WSL 使用注意事项
1. **从 Windows 浏览器访问服务**：WSL 与 Windows 共享网络栈，直接访问 `localhost:端口` 即可（如前端 `localhost:5173`、HDFS Web `localhost:9870`）。
2. **勿把代码放 `/mnt/c/`**：跨文件系统 9P 挂载性能差，且会写回 C 盘。代码放 WSL 根内（如 `~/projects`）或 `D:\wsl` 下。
3. **WSL 内存**：如需限制，可在 Windows 侧 `C:\Users\<你>\.wslconfig` 设 `memory=6GB`，但**本机 C 盘空间紧张，建议不要给太大，且发行版已在 D 盘**。
4. **服务非开机自启**：WSL 重启后需重新 `start_services.sh`（无 systemd 自动拉起）。
5. **Python 版本**：系统默认 `python3` 是 3.14，但 PySpark 必须用 `py311`（3.11）。脚本已通过 alias 与 `PYSPARK_PYTHON` 锁定。

---

## 七、已就绪 vs 待办

✅ 已就绪：WSL(D盘) + Java11 + Python3.11(Scrapy/PySpark/PyMySQL) + MySQL(housing库) + Node20 + Hadoop3.4(伪分布式) + Spark3.4 + **Java17 + Maven + Spring Boot 3.3.5 后端骨架**

⬜ 仍可继续（非阻塞，按论文节奏推进）：
- 前端 Vite + Vue3 + ECharts 项目初始化（Node 已就绪，可随时 `npm create`）
- 爬虫 Scrapy 项目初始化与首个目标站点解析
- Spark 清洗/聚合作业（读 HDFS→写 MySQL 明细→写 stat_* 指标）

---

## 八、Spring Boot 后端项目（已脚手架）

> 用户已选定 **Spring Boot 3.x**（设计文档二选一），骨架已生成在 WSL 内。

**项目位置（D 盘 vhdx 内）**：`/home/lenovo/housing-backend`
Windows 侧访问路径：`\\wsl$\Ubuntu\home\lenovo\housing-backend`（IntelliJ / VS Code 可直接打开）

**技术栈**：Spring Boot 3.3.5 + Java 17 + Spring Data JPA + MySQL Connector/J + Lombok，构建用 Maven 3.9.12。

**包结构**：`com.housing.backend` → `entity / repository / service / controller / dto / config`

**已实现的 6 个接口**（严格对应设计文档 4.1 节）：

| 接口 | 参数 | 数据来源 |
|------|------|----------|
| `GET /api/region/avg-price` | `city` | `stat_region_avg` |
| `GET /api/layout/distribution` | `city`, `district?` | `stat_layout_dist` + `stat_area_bucket` |
| `GET /api/community/top10` | `city`, `district?` | `stat_community_top10` |
| `GET /api/trend/monthly` | `city`, `months=6` | `stat_monthly_trend` |
| `GET /api/houses` | `city`,`district?`,`layout?`,`minArea?`,`maxArea?`,`page`,`size` | `house_listing`（可选筛选+分页） |
| `GET /api/predict/price` | `city` | `stat_predict`（可选模块） |

返回统一包装 `{code, message, data}`。

**数据库**：`sql/init_db.sql` 已建好 7 张表（含 `house_listing` 与 6 张 `stat_*`），并已导入 `housing` 库。JPA 设为 `ddl-auto: none`（表结构由 Spark 维护）。

**构建与运行（注意 Java 版本）**：
```bash
# 后端需 Java 17；请用 JAVA17_HOME 而非大数据栈的 Java 11
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH="$JAVA_HOME/bin:$PATH"
cd /home/lenovo/housing-backend
mvn -q compile            # 首次会从 Maven Central 下载依赖，需联网
mvn spring-boot:run       # 启动后监听 http://localhost:8080
```
- CORS 已放开 `/api/**`，允许 Vue 开发服务器(5173)跨域。
- MySQL 连接信息：`housing / housing123 @ localhost:3306`。

**下一步（非阻塞）**：填充真实字段口径的 DTO、加 Swagger 文档、与前端联调；Spark 作业写入 `stat_*` 后接口即有数据。

## 九、运维脚本索引（均在 `D:\wsl\scripts\`）
| 脚本 | 作用 |
|------|------|
| `setup_mysql_node.sh` | 安装 MySQL + Node（已执行） |
| `setup_miniconda.sh` | 安装 Miniconda + py311 + Python 依赖（已执行） |
| `setup_springboot_env.sh` | 安装 Java 17 + Maven（已执行） |
| `setup_spark_hadoop.sh` | 下载并解压 Spark/Hadoop（已执行） |
| `config_spark_hadoop.sh` | 伪分布式配置 + SSH 免密 + NameNode 格式化（已执行） |
| `build_backend.sh` | 用 Java 17 编译 Spring Boot 后端 |
| `start_services.sh` | 一键启动 sshd/MySQL/HDFS |
| `restart_mysql.sh` | 单独重启 MySQL 并校验 |
| `check_env.sh` | 环境版本与运行状态校验 |
| `check_ports.sh` | 直接探活 22/3306/8080/9870 端口与 HDFS 报告 |
| `run_backend.sh` | 起 MySQL + 启动后端 + 冒烟测试 6 接口 |
| `restart_and_test_backend.sh` | 重启后端并冒烟测试 |
| `poll_backend.sh` | 轮询 8080 直至就绪 |

---

## 十、最终验证结果（2026-09-08 实测）

**结论：整套 WSL 本地开发环境安装已完成，全链路可运行。**

启停说明：本 WSL 为无 systemd 的普通发行版，服务不会开机自启。每次进入 WSL 后先执行 `bash /mnt/d/wsl/scripts/start_services.sh` 拉起 sshd/MySQL/HDFS，再启动后端即可。服务一旦启动会持续运行（distro 内有常驻进程即不退出）。

实测监听与状态（`check_ports.sh`）：

| 端口 | 服务 | 状态 |
|------|------|------|
| 22 | sshd | 运行（Hadoop 免密依赖） |
| 3306 / 33060 | MySQL 8.4 | 运行，`housing` 库可连 |
| 9870 | HDFS NameNode | 运行，1 个 Live datanode，容量 ~1 TB |
| 8080 | Spring Boot 后端 | 运行，6 接口全部 HTTP 200 |

**后端 6 接口冒烟测试（带 `city` 默认值，均 HTTP 200）**：
- `/api/houses` 房源列表（分页）
- `/api/region/avg-price` 区域均价
- `/api/layout/distribution` 户型分布
- `/api/community/top10` 小区 TOP10
- `/api/trend/monthly` 月度走势
- `/api/predict/price` 价格预测（占位，待 Spark 作业写入 `stat_predict`）

> 说明：首次 `mvn spring-boot:run` 需从 Maven Central 下载全部依赖 + Spring 冷启动，约 3~5 分钟；之后热启动约 8 秒。若遇 Maven Central 拉取慢，可在 `~/.m2/settings.xml` 配置阿里云镜像。

**待你填充真实数据后接口即出数**：当前 7 张表已建好但为空，前端联调时接口返回空数组（HTTP 200）。Spark 清洗作业写入 `stat_*` 表、Scrapy 写入 `house_listing` 后，看板即有数据。
