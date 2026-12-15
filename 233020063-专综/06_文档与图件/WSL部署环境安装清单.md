# 二手房价可视化系统 —— WSL 本地部署环境安装清单

> 配套文档：《基于 Spark 的二手房价数据可视化系统设计方案.md》
> 部署目标：**本地 WSL（Windows Subsystem for Linux，Ubuntu 22.04 LTS 推荐）**
> 文档定位：把设计方案里的技术选型，落地为一份「在 WSL 上装什么、装哪个版本、怎么装、装完怎么验证」的行动清单。
> 运行形态：HDFS / Spark 采用**伪分布式（单机）**，满足毕设数据量（数万~数十万条）。

---

## 一、组件总览（必装 / 选装一目了然）

| # | 层级 | 组件 | 推荐版本 | 作用 | 安装方式 | 必需 |
|---|---|---|---|---|---|---|
| 1 | 基础 | Ubuntu (WSL) | 22.04 LTS | 运行载体 | Microsoft Store / `wsl --install` | 必需 |
| 2 | 基础 | OpenJDK | 11 (LTS) | Hadoop/Spark 运行依赖 | `apt` | 必需 |
| 3 | 基础 | Python | 3.9 / 3.10 | 爬虫 + PySpark | `apt` + venv | 必需 |
| 4 | 采集 | Scrapy | 2.11+ | 网页房源抓取 | `pip` | 必需 |
| 5 | 存储 | Hadoop (HDFS) | 3.3.x / 3.4.x | 原始数据落盘（伪分布式） | 二进制解压 | 必需 |
| 6 | 计算 | Spark (PySpark) | 3.4.x | 清洗 + 聚合 | 二进制解压 | 必需 |
| 7 | 仓库 | MySQL | 8.0 | 明细 + 指标表 | `apt` / MySQL APT Repo | 必需 |
| 8 | 后端 | Django | 4.x | REST API（二选一） | `pip` | 二选一 |
| 8' | 后端 | Spring Boot | 3.x | REST API（二选一） | SDKMAN / Maven | 二选一 |
| 9 | 前端 | Node.js | 18 / 20 LTS | Vite 构建 Vue | NodeSource / `apt` | 必需 |
| 10 | 前端 | Vue 3 + ECharts 5 | 最新稳定 | 可视化看板 | `npm` | 必需 |
| 11 | 可选 | Hive | 3.x | 中间数据仓库 | 二进制解压 | 选装 |
| 12 | 可选 | scrapy-redis | 最新 | 分布式爬虫扩展 | `pip` | 选装 |
| 13 | 可选 | Airflow | 2.x | 定时调度重跑作业 | `pip` | 选装 |

---

## 二、版本兼容性矩阵（**先读这一段，避免装完跑不起来**）

这是 WSL 部署最容易踩坑的地方，必须锁定一组 mutually compatible 的版本：

| 组件 | 推荐版本 | 兼容性约束 |
|---|---|---|
| **OpenJDK** | **11 (LTS)** | Hadoop 3.3/3.4 官方支持 Java 8/11；Spark 3.4 支持 8/11/17。**全栈统一用 Java 11** 最稳。不要用 Java 8 以外的实验组合。 |
| **Python** | **3.9 或 3.10** | PySpark 3.4 仅支持 **Python 3.8–3.11**。**切勿用 Python 3.12+** 配 PySpark 3.4（会报 ABI 不兼容）。Ubuntu 22.04 自带 3.10，刚好合适。 |
| **Hadoop** | **3.3.6 或 3.4.0** | 需与 Spark 的预编译 Hadoop 版本匹配（见下）。 |
| **Spark** | **3.4.x** | 下载 **`spark-3.4.x-bin-hadoop3.tgz`**（已带 Hadoop 3 依赖）。若下 `without-hadoop` 版需自行配置 `SPARK_DIST_CLASSPATH`，新手不建议。 |
| **MySQL** | **8.0** | Connector/J 驱动用 8.0.x；PySpark/后端连接需用 `mysql-connector-j` 或 `pymysql`。 |
| **Node.js** | **18 或 20 LTS** | Vite 5 要求 Node ≥ 18；Vue 3 + ECharts 5 在此范围均可。 |

> ⚠️ **版本铁律**：Java 11 + Python 3.10 + Spark 3.4-bin-hadoop3 + Hadoop 3.4 + MySQL 8.0 + Node 20，这套组合在 WSL Ubuntu 22.04 上经过大量毕设验证，优先照此装。

---

## 三、前置准备（WSL 本体）

### 3.1 安装 WSL + Ubuntu
在 **Windows 的 PowerShell（管理员）** 执行（不是 WSL 里）：
```powershell
wsl --install -d Ubuntu-22.04
```
安装完成后首次启动会要求设置 Linux 用户名/密码。

### 3.2 启用 systemd（MySQL、SSH 等需要）
WSL2 新版已支持 systemd。编辑 `/etc/wsl.conf`：
```ini
[boot]
systemd=true
```
然后在 PowerShell 执行 `wsl --shutdown` 重启 WSL 生效。验证：
```bash
ps -p 1 -o comm=   # 输出 systemd 即成功
```

### 3.3 基础工具
进入 WSL（Ubuntu）后：
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y curl wget vim git net-tools openssh-server \
     build-essential software-properties-common tzdata
# 设置时区（避免日志时间错乱）
sudo dpkg-reconfigure tzdata   # 选 Asia/Shanghai
```

---

## 四、分步安装

### 步骤 1 ｜ OpenJDK 11
```bash
sudo apt install -y openjdk-11-jdk
java -version          # 应显示 11.x
# 写入环境变量 ~/.bashrc
echo 'export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64' >> ~/.bashrc
echo 'export PATH=$JAVA_HOME/bin:$PATH' >> ~/.bashrc
source ~/.bashrc
```

### 步骤 2 ｜ Python 3.10 + 虚拟环境 + Scrapy
```bash
sudo apt install -y python3.10 python3.10-venv python3-pip
# 为项目建独立虚拟环境（强烈建议，避免污染系统 Python）
python3 -m venv ~/envs/housing
source ~/envs/housing/bin/activate
pip install --upgrade pip
pip install "scrapy>=2.11" pymysql mysql-connector-j pyspark==3.4.*
```
> 注：`pyspark` 也可不装（步骤4直接解压 Spark 二进制即可用 `spark-submit`）。装它是为了方便在 Python 里直接 `import pyspark` 写作业。

### 步骤 3 ｜ Hadoop 3.4（伪分布式 HDFS）
```bash
cd /opt && sudo wget https://archive.apache.org/dist/hadoop/common/hadoop-3.4.0/hadoop-3.4.0.tar.gz
sudo tar -xzf hadoop-3.4.0.tar.gz && sudo mv hadoop-3.4.0 /opt/hadoop
sudo chown -R $USER:$USER /opt/hadoop
```
写入 `~/.bashrc`：
```bash
export HADOOP_HOME=/opt/hadoop
export PATH=$HADOOP_HOME/bin:$HADOOP_HOME/sbin:$PATH
export HADOOP_CONF_DIR=$HADOOP_HOME/etc/hadoop
```
配置伪分布式（`$HADOOP_HOME/etc/hadoop/` 下）：
- `core-site.xml`：`fs.defaultFS = hdfs://localhost:9000`
- `hdfs-site.xml`：`dfs.replication=1`，`dfs.namenode.name.dir`、`dfs.datanode.data.dir` 指向本地目录
- `hadoop-env.sh`：`export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64`
- `mapred-site.xml` / `yarn-site.xml`：伪分布式可先用 local，YARN 可选

SSH 免密（HDFS 启动需要）：
```bash
sudo service ssh start
ssh-keygen -t rsa -P "" -f ~/.ssh/id_rsa
cat ~/.ssh/id_rsa.pub >> ~/.ssh/authorized_keys
ssh localhost   # 应能无密码登录
```
格式化并启动：
```bash
hdfs namenode -format
start-dfs.sh
hdfs dfsadmin -report   # 看到 Live datanodes: 1 即成功
hdfs dfs -mkdir -p /housing/raw
```

### 步骤 4 ｜ Spark 3.4（PySpark）
```bash
cd /opt && sudo wget https://archive.apache.org/dist/spark/spark-3.4.4/spark-3.4.4-bin-hadoop3.tgz
sudo tar -xzf spark-3.4.4-bin-hadoop3.tgz && sudo mv spark-3.4.4-bin-hadoop3 /opt/spark
sudo chown -R $USER:$USER /opt/spark
```
写入 `~/.bashrc`：
```bash
export SPARK_HOME=/opt/spark
export PATH=$SPARK_HOME/bin:$PATH
export PYTHONPATH=$SPARK_HOME/python:$PYTHONPATH
export PYSPARK_PYTHON=~/envs/housing/bin/python
```
验证：
```bash
spark-submit --version      # 显示 3.4.x
# 跑一个 local[*] 作业测试
spark-submit --master local[2] $SPARK_HOME/examples/src/main/python/pi.py 10
```

### 步骤 5 ｜ MySQL 8.0
```bash
sudo apt install -y mysql-server
sudo service mysql start
sudo mysql_secure_installation   # 设置 root 密码、移除匿名用户
```
建库建用户与表（对应设计方案 2.3）：
```sql
CREATE DATABASE housing DEFAULT CHARSET utf8mb4;
CREATE USER 'housing'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL ON housing.* TO 'housing'@'localhost';
FLUSH PRIVILEGES;
```
> 表结构（`house_listing` 及 `stat_*` 系列）按设计方案 2.3 在清洗作业首次写入时建，或先手动 `CREATE TABLE`。

### 步骤 6 ｜ 后端（Django 或 Spring Boot，二选一）
**方案 A：Django 4.x（推荐，与 Python 栈统一）**
```bash
source ~/envs/housing/bin/activate
pip install "django>=4.2" djangorestframework pymysql
django-admin startproject housing_api
```
**方案 B：Spring Boot 3.x（若论文侧重 Java 生态）**
```bash
curl -s "https://get.sdkman.io" | bash && source "$HOME/.sdkman/bin/sdkman-init.sh"
sdk install java 17.0.10-tem
sdk install springboot
```
> 论文需明确「二选一」的取舍说明（设计方案 1.3 备注）。

### 步骤 7 ｜ 前端（Node + Vue 3 + ECharts 5）
```bash
# Node 20 LTS（用 NodeSource，避免 apt 版本过旧）
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
node -v && npm -v
# 创建 Vue 3 + Vite 项目
npm create vite@latest housing-dashboard -- --template vue
cd housing-dashboard
npm install
npm install echarts                       # 图表库
npm install axios                         # 调后端 API
npm run dev                               # 开发预览
```

---

## 五、目录与端口规划（WSL 内）

| 项目 | 路径 / 地址 | 说明 |
|---|---|---|
| Hadoop 家目录 | `/opt/hadoop` | HDFS 伪分布式 |
| Spark 家目录 | `/opt/spark` | 计算引擎 |
| 数据根 | `hdfs://localhost:9000/housing/raw` | 原始 JSON/CSV |
| MySQL | `localhost:3306` / 库 `housing` | 明细 + 指标 |
| 后端 API | `0.0.0.0:8000`（Django）或 `:8080`（Spring） | REST 接口 |
| 前端看板 | `localhost:5173`（Vite dev） | 答辩演示用 |
| Python 虚拟环境 | `~/envs/housing` | 爬虫 + PySpark 作业 |

> **WSL 端口访问**：默认 WSL2 的 `localhost` 服务可从 Windows 浏览器直接访问（如 `http://localhost:5173`）。若访问不通，用 `wsl hostname -I` 取 WSL IP 访问，或在 `.wslconfig` 配置端口转发。

---

## 六、部署完成检查清单（逐条打勾）

- [ ] `java -version` → 11.x
- [ ] `python3 --version` → 3.10.x；虚拟环境 `~/envs/housing` 已激活
- [ ] `scrapy version` → 2.11+
- [ ] `hdfs dfsadmin -report` → Live datanodes: 1；`/housing/raw` 已建
- [ ] `spark-submit --version` → 3.4.x；`local[2]` 跑通 pi 示例
- [ ] `mysql -uroot -p` 可登录；`housing` 库与 `housing` 用户已建
- [ ] 后端可启动并 `curl` 通一个测试接口
- [ ] 前端 `npm run dev` 起得来，浏览器可见空壳页面
- [ ] 全链路冒烟：造 10 条假数据 → 上传 HDFS → Spark 清洗写 MySQL → 后端读 → 前端图表渲染

---

## 七、可选组件（按需加装）

| 组件 | 用途 | 安装 |
|---|---|---|
| **Hive 3.x** | 中间数据仓库，SQL 化 HDFS | 解压 + 配 `HIVE_HOME` + 元数据库（MySQL） |
| **scrapy-redis** | 爬虫分布式扩展 | `pip install scrapy-redis` |
| **Airflow 2.x** | 定时重跑清洗+聚合（工程化加分） | `pip install apache-airflow` + 初始化 DB |
| **线性回归预测** | 设计方案 3.3 可选模块 | PySpark MLlib 或 pandas + sklearn |

---

## 八、WSL 部署常见坑

1. **内存不足**：HDFS + Spark + MySQL 同机跑，建议 WSL 分配 ≥ 4GB。在 Windows 用户目录建 `.wslconfig`：
   ```ini
   [wsl2]
   memory=6GB
   processors=4
   ```
   改完 `wsl --shutdown` 重启。
2. **Java 版本冲突**：确保 `JAVA_HOME` 指向 11，且 `java -version` 与 Hadoop/Spark 一致。
3. **Python 版本踩雷**：PySpark 3.4 不支持 3.12，务必用 3.9/3.10。
4. **Windows 与 WSL 文件系统混用**：项目代码放 WSL 内（`~/` 或 `/opt`），**不要放 `/mnt/c/`**（I/O 极慢、HDFS 可能报错）。
5. **HDFS 启动失败**：多半是 SSH 未免密或 `JAVA_HOME` 未配到 `hadoop-env.sh`，按步骤 3 复查。
6. **端口被 Windows 占用**：如 3306/8000 被宿主机程序占用，改 WSL 内端口或停止宿主机对应服务。

---

## 九、一键环境验证脚本（装完后跑一遍）

保存为 `~/check_env.sh`，`bash ~/check_env.sh`：
```bash
#!/usr/bin/env bash
echo "== Java ==";        java -version 2>&1 | head -1
echo "== Python ==";       python3 --version
echo "== Scrapy ==";       scrapy version 2>&1 | head -1
echo "== Hadoop ==";       hdfs version 2>&1 | head -1
echo "== Spark ==";        spark-submit --version 2>&1 | grep -i version | head -1
echo "== MySQL ==";        mysql --version
echo "== Node ==";         node --version
echo "== HDFS 存活节点 =="; hdfs dfsadmin -report 2>/dev/null | grep "Live datanodes"
```
全部正常打印即代表部署环境就绪，可进入「阶段 1 爬虫实现」（见设计方案第六章）。
