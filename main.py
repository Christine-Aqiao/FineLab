"""
FineLab研帆 V1.0 - 系统5
启动: python main.py → http://localhost:8005
"""
import json, random, time, hashlib, sqlite3, io, csv, os, copy
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager

from fastapi import FastAPI, Form, HTTPException, Query, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).parent
DB_PATH = str(BASE_DIR / "finelab.db")
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="FineLab研帆 V1.0", version="1.0")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, username TEXT, password TEXT, name TEXT,
            role TEXT, college TEXT, title TEXT, avatar TEXT, phone TEXT, email TEXT
        );
        CREATE TABLE IF NOT EXISTS projects(
            id INTEGER PRIMARY KEY, name TEXT, proj_no TEXT, type TEXT,
            field TEXT, leader_id INTEGER, budget REAL, used REAL,
            status TEXT, start_date TEXT, end_date TEXT, college TEXT,
            members TEXT, changes TEXT
        );
        CREATE TABLE IF NOT EXISTS achievements(
            id INTEGER PRIMARY KEY, title TEXT, type TEXT, field TEXT,
            author TEXT, college TEXT, patent_no TEXT, abstract TEXT,
            journal TEXT, year INTEGER, citations INTEGER, influence REAL,
            transfer REAL, project_id INTEGER, fund_no TEXT, authors_full TEXT
        );
        CREATE TABLE IF NOT EXISTS enterprises(
            id INTEGER PRIMARY KEY, name TEXT, industry TEXT, scale TEXT,
            needs TEXT, budget TEXT, location TEXT, contact TEXT,
            address TEXT, contact_person TEXT, contact_phone TEXT, match_detail TEXT
        );
        CREATE TABLE IF NOT EXISTS delegations(
            id INTEGER PRIMARY KEY, teacher_id INTEGER, assistant_id INTEGER,
            project_id INTEGER, scope TEXT, max_amount REAL,
            start_date TEXT, end_date TEXT, status TEXT
        );
        CREATE TABLE IF NOT EXISTS expenses(
            id INTEGER PRIMARY KEY, project_id INTEGER, user_id INTEGER,
            amount REAL, category TEXT, status TEXT, ai_confidence REAL,
            risk_level TEXT, created_at TEXT, notes TEXT,
            reason TEXT, invoice_type TEXT, payment_method TEXT, file_path TEXT
        );
        CREATE TABLE IF NOT EXISTS history_log(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, user_name TEXT, page TEXT, action TEXT,
            detail TEXT, snapshot TEXT, created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS proposals(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, title TEXT, proposal_type TEXT, status TEXT,
            form_data TEXT, review_result TEXT, file_path TEXT,
            created_at TEXT, updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS project_documents(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER, filename TEXT, file_size INTEGER,
            uploader_id INTEGER, uploader_name TEXT, uploaded_at TEXT
        );
        CREATE TABLE IF NOT EXISTS document_logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER, user_name TEXT, action TEXT, detail TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS milestones(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER, name TEXT, status TEXT, planned_date TEXT,
            actual_date TEXT, sort_order INTEGER
        );
        CREATE TABLE IF NOT EXISTS role_permissions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT, menu_id TEXT, can_view INTEGER DEFAULT 1,
            can_edit INTEGER DEFAULT 0, field_visibility TEXT DEFAULT 'visible'
        );
        """)
        if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            seed(db)
        db.commit()


def seed(db):
    users = [
        (1, 'admin', 'admin123', '周老师', 'super_admin', '信息化处', '系统管理员', 'SA', '13800001001', 'admin@univ.edu.cn'),
        (2, 'dept_admin', 'admin123', '赵老师', 'dept_admin', '科研处', '科研处处长', 'DA', '13800001002', 'zhao@univ.edu.cn'),
        (3, 'teacher_sun', 'admin123', '孙教授', 'teacher', '计算机学院', '教授/博导', 'TE', '13800002001', 'sun@univ.edu.cn'),
        (4, 'student_lin', 'admin123', '林师兄', 'assistant', '计算机学院', '博士研究生', 'AS', '13800003001', 'lin@univ.edu.cn'),
        (5, 'reviewer_wang', 'admin123', '王教授', 'reviewer', '学术委员会', '评审专家', 'RE', '13800004001', 'wang@univ.edu.cn'),
        (6, 'teacher_li', 'admin123', '李建国', 'teacher', '材料学院', '教授', 'TE', '13800002002', 'lijg@univ.edu.cn'),
        (7, 'teacher_wang', 'admin123', '王芳', 'teacher', '自动化学院', '副教授', 'TE', '13800002003', 'wangf@univ.edu.cn'),
    ]
    db.executemany("INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?,?)", users)

    projects = [
        (1, '基于深度学习的医学影像分析研究', '2024NSFC058', '国自然·面上项目', '人工智能', 3, 580000, 420000, 'active', '2024-01-01', '2027-12-31', '计算机学院', '张明远,李四,王五', '[2025-03]预算科目调整'),
        (2, '碳纤维复合材料轻量化关键技术', '2023YFB0612', '国家重点研发·课题', '材料科学', 6, 1200000, 680000, 'active', '2023-06-01', '2026-05-31', '材料学院', '李建国,赵六', '[2024-09]成员变更'),
        (3, '工业知识图谱与故障诊断系统', '2024J01234', '省自然·面上项目', '工业互联网', 7, 300000, 210000, 'active', '2024-03-01', '2027-02-28', '自动化学院', '王芳,刘伟', ''),
        (4, '高效钙钛矿太阳能电池研究', '2024NSFC089', '国自然·重点项目', '新能源', 3, 2800000, 1200000, 'active', '2024-06-01', '2028-05-31', '化学化工学院', '陈晓东,周雪', '[2025-01]协作单位变更'),
        (5, '边缘-云协同视频分析平台', '2023J05678', '省重点研发', '边缘计算', 3, 800000, 520000, 'active', '2023-09-01', '2026-08-31', '计算机学院', '刘伟,张明远', ''),
        (6, '扩散模型药物分子设计', '2025NSFC012', '国自然·青年基金', '药物研发', 7, 300000, 85000, 'active', '2025-01-01', '2027-12-31', '生命科学学院', '周雪,孙教授', ''),
        (7, '面向6G智能超表面技术', '2024ZD0123', '国家重点研发', '通信技术', 3, 1500000, 630000, 'active', '2024-04-01', '2027-03-31', '信通学院', '刘伟,李建国', ''),
        (8, '大模型压缩与边缘部署', '2023NSFC045', '国自然·面上项目', '人工智能', 3, 550000, 480000, 'closed', '2023-01-01', '2025-12-31', '计算机学院', '张明远,王芳', '已结题'),
    ]
    db.executemany("INSERT INTO projects VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", projects)

    achievements = [
        (1, 'Deep Learning for Medical Image Analysis', 'SCI一区', '人工智能', '张明远', '计算机学院', '', '系统综述深度学习在医学影像分析中的最新进展', 'IEEE TPAMI', 2024, 156, 92.5, 88.0, 1, '2024NSFC058', '张明远*,李四'),
        (2, 'Attention-Enhanced CNN for Nodule Detection', 'SCI一区', '人工智能', '张明远', '计算机学院', '', '融合注意力机制的CNN肺结节检测网络', 'Medical Image Analysis', 2023, 89, 88.3, 85.2, 1, '2024NSFC058', '张明远*,李四'),
        (3, 'Knowledge Graph for Industrial Fault Diagnosis', 'SCI二区', '工业互联网', '王芳', '自动化学院', '', '构建覆盖200+种设备的故障知识图谱', 'IEEE TII', 2024, 45, 78.6, 82.0, 3, '2024J01234', '王芳*,刘伟'),
        (4, 'Edge-Cloud Collaborative Video Analytics', 'SCI一区', '边缘计算', '刘伟', '信通学院', '', '边缘云两级协同视频分析架构', 'IEEE JSAC', 2024, 67, 85.1, 79.5, 5, '2023J05678', '刘伟*,张明远'),
        (5, 'Perovskite Solar Cells Stability Enhancement', 'SCI一区', '新能源', '陈晓东', '化学化工学院', '', '界面钝化实现钙钛矿电池稳定性大幅提升', 'Nature Energy', 2024, 210, 95.8, 94.5, 4, '2024NSFC089', '陈晓东*,周雪'),
        (6, 'Diffusion Models for De Novo Drug Design', 'SCI一区', '药物研发', '周雪', '生命科学学院', '', '扩散模型实现靶向药物分子从头设计', 'Nature Comp Sci', 2025, 45, 82.1, 90.0, 6, '2025NSFC012', '周雪*,孙教授'),
        (7, 'Carbon Fiber Composite Lightweight Design', 'SCI一区', '材料科学', '李建国', '材料学院', '', '拓扑优化碳纤维复合材料轻量化方法', 'Composites Sci Tech', 2024, 78, 86.5, 88.5, 2, '2023YFB0612', '李建国*,赵六'),
        (8, 'Large-Scale GNN Training Acceleration', 'SCI二区', '人工智能', '张明远', '计算机学院', '', '大规模图神经网络训练加速方案', 'IEEE TPDS', 2023, 120, 80.2, 72.0, 8, '2023NSFC045', '张明远*,王芳'),
        (9, '医学影像病灶自动识别算法', '发明专利', '人工智能', '张明远', '计算机学院', 'CN202310012345.6', '改进ResNet-152+注意力机制', '', 2024, 23, 87.5, 92.0, 1, '', '张明远'),
        (10, '碳纤维轻量化结构设计方法', '发明专利', '材料科学', '李建国', '材料学院', 'CN202310098765.2', '拓扑优化轻量化结构设计', '', 2024, 18, 82.3, 88.5, 2, '', '李建国'),
        (11, '钙钛矿电池界面钝化制备工艺', '发明专利', '新能源', '陈晓东', '化学化工学院', 'CN202310056789.0', '界面钝化钙钛矿电池制备', '', 2024, 31, 91.2, 94.5, 4, '', '陈晓东'),
        (12, '边缘云协同视频分析平台', '发明专利', '边缘计算', '刘伟', '信通学院', 'CN202310087654.1', '边缘云两级协同分析架构', '', 2024, 15, 80.8, 86.3, 5, '', '刘伟'),
        (13, '工业设备故障智能诊断系统V2.0', '软件著作权', '工业互联网', '王芳', '自动化学院', '2024SR0123456', '覆盖200+种设备故障诊断', '', 2024, 8, 72.5, 80.0, 3, '', '王芳'),
        (14, '医学影像AI辅助诊断平台', '软件著作权', '人工智能', '张明远', '计算机学院', '2024SR0234567', '集成多种AI模型辅助诊断', '', 2024, 12, 76.8, 85.0, 1, '', '张明远'),
        (15, '教育部自然科学一等奖', '省部级奖励', '人工智能', '张明远', '计算机学院', '', '医学影像智能分析关键技术及应用', '', 2023, 0, 95.0, 0, 1, '', '张明远团队'),
        (16, '中国材料研究学会科技进步奖', '学会奖励', '材料科学', '李建国', '材料学院', '', '碳纤维复合材料轻量化关键技术', '', 2024, 0, 88.0, 0, 2, '', '李建国团队'),
    ]
    db.executemany("INSERT INTO achievements VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", achievements)

    enterprises = [
        (1, '深睿医疗科技有限公司', '医疗器械·AI辅助诊断', 'B轮·300人', '医学影像AI算法、病灶自动检出技术', '500-800万元', '深圳', 'contact@shenrui.com', '深圳市南山区科技园', '张总', '0755-88886666', '核心技术高度契合：成果中的深度学习病灶检测算法可直接应用于肺结节CT筛查产品线'),
        (2, '蔚来汽车（NIO）', '新能源汽车', '上市·30000+人', '车身轻量化材料、碳纤维结构设计', '2000-5000万元', '合肥/上海', 'rd@nio.com', '合肥市经济技术开发区', '李总监', '0551-66668888', '技术方向匹配：碳纤维复合材料轻量化技术可应用于电池包壳体和车身结构件'),
        (3, '三一重工股份有限公司', '工程机械·智能制造', '上市·50000+人', '工业设备故障预测、知识图谱构建', '1000-3000万元', '长沙', 'rd@sany.com.cn', '长沙市经济技术开发区', '王部长', '0731-88889999', '工业知识图谱技术可直接迁移至工程机械预测性维护场景'),
        (4, '隆基绿能科技股份有限公司', '光伏·新能源', '上市·40000+人', '高效太阳能电池技术、钙钛矿叠层工艺', '5000万-1亿元', '西安', 'tech@longi.com', '西安市高新区', '陈博士', '029-88887777', '钙钛矿界面钝化技术与企业叠层电池路线高度匹配'),
        (5, '海康威视数字技术股份有限公司', '安防·智能视频分析', '上市·60000+人', '视频流AI分析、边缘计算架构', '3000-5000万元', '杭州', 'rd@hikvision.com', '杭州市滨江区', '刘经理', '0571-88885555', '边缘云协同计算架构可优化现有视频分析产品线'),
        (6, '药明康德新药开发有限公司', 'CRO·AI制药', '上市·30000+人', 'AI分子生成、虚拟筛选', '2000-4000万元', '上海', 'ai@wuxiapptec.com', '上海市浦东新区', '赵博士', '021-66667777', '扩散模型药物设计能力与企业AI制药平台互补'),
        (7, '大疆创新科技有限公司', '无人机·机器人', '未上市·14000人', '轻量化结构设计、复合材料应用', '1000-2000万元', '深圳', 'rd@dji.com', '深圳市南山区', '孙总', '0755-99998888', '碳纤维轻量化技术可用于无人机机身结构优化'),
        (8, '华为技术有限公司', 'ICT·AI基础设施', '未上市·200000+人', 'AI算力底座、大模型训练推理优化', '面议', '深圳', 'research@huawei.com', '深圳市龙岗区', '周首席', '0755-88880000', '大模型压缩与边缘部署技术与企业端侧AI战略一致'),
    ]
    db.executemany("INSERT INTO enterprises VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", enterprises)

    db.execute("INSERT INTO delegations VALUES (1,3,4,1,'报销|成果归档',5000,'2026-06-01','2026-12-31','active')")

    # Seed milestones for projects
    for pid in range(1, 9):
        milestones = [
            (pid, '任务书签署', 'completed', '2024-01-15', '2024-01-10', 1),
            (pid, '经费首批拨付', 'completed', '2024-03-01', '2024-03-05', 2),
            (pid, '中期考核汇报', 'in_progress' if pid <= 6 else 'pending', '2025-06-01', None, 3),
            (pid, '最终结题验收', 'pending', '2027-12-31' if pid != 8 else '2025-12-31', None, 4),
        ]
        db.executemany("INSERT INTO milestones (project_id, name, status, planned_date, actual_date, sort_order) VALUES (?,?,?,?,?,?)", milestones)

    # Seed role_permissions
    default_menus = [
        ('super_admin', 'dashboard', 1, 1, 'visible'),
        ('super_admin', 'auth_accounts', 1, 1, 'visible'),
        ('super_admin', 'auth_roles', 1, 1, 'visible'),
        ('super_admin', 'data_sources', 1, 1, 'visible'),
        ('super_admin', 'data_parse', 1, 1, 'visible'),
        ('super_admin', 'data_clean', 1, 1, 'visible'),
        ('super_admin', 'data_archive', 1, 1, 'visible'),
        ('super_admin', 'fund_budget', 1, 1, 'visible'),
        ('super_admin', 'achv_archive', 1, 1, 'visible'),
        ('super_admin', 'achv_eval', 1, 1, 'visible'),
        ('super_admin', 'trans_match', 1, 1, 'visible'),
        ('super_admin', 'dash_bigscreen', 1, 1, 'visible'),
        ('super_admin', 'audit_logs', 1, 1, 'visible'),
        ('super_admin', 'messages', 1, 1, 'visible'),
        ('super_admin', 'project_mgmt', 1, 1, 'visible'),
        ('super_admin', 'proj_workbench', 1, 1, 'visible'),
        ('super_admin', 'proposals_archive', 1, 1, 'visible'),
        ('teacher', 'dashboard', 1, 1, 'visible'),
        ('teacher', 'auth_delegation', 1, 1, 'visible'),
        ('teacher', 'data_archive', 1, 0, 'visible'),
        ('teacher', 'proj_opportunities', 1, 1, 'visible'),
        ('teacher', 'proj_workbench', 1, 1, 'visible'),
        ('teacher', 'proposals_archive', 1, 1, 'visible'),
        ('teacher', 'fund_reimburse', 1, 1, 'visible'),
        ('teacher', 'fund_budget', 1, 1, 'visible'),
        ('teacher', 'achv_archive', 1, 1, 'visible'),
        ('teacher', 'achv_eval', 1, 1, 'visible'),
        ('teacher', 'trans_match', 1, 1, 'visible'),
        ('teacher', 'project_mgmt', 1, 1, 'visible'),
        ('teacher', 'messages', 1, 1, 'visible'),
        ('assistant', 'dashboard', 1, 0, 'visible'),
        ('assistant', 'auth_tasks', 1, 1, 'visible'),
        ('assistant', 'fund_reimburse', 1, 1, 'visible'),
        ('assistant', 'achv_archive', 1, 1, 'visible'),
        ('assistant', 'project_mgmt', 1, 0, 'visible'),
        ('assistant', 'messages', 1, 1, 'visible'),
        ('reviewer', 'dashboard', 1, 0, 'visible'),
        ('reviewer', 'achv_archive', 1, 0, 'visible'),
        ('reviewer', 'achv_eval', 1, 1, 'visible'),
        ('reviewer', 'reviewer_workbench', 1, 1, 'visible'),
        ('reviewer', 'messages', 1, 1, 'visible'),
        ('dept_admin', 'dashboard', 1, 1, 'visible'),
        ('dept_admin', 'auth_accounts', 1, 1, 'visible'),
        ('dept_admin', 'auth_roles', 1, 1, 'visible'),
        ('dept_admin', 'data_archive', 1, 1, 'visible'),
        ('dept_admin', 'fund_budget', 1, 1, 'visible'),
        ('dept_admin', 'achv_archive', 1, 1, 'visible'),
        ('dept_admin', 'dash_bigscreen', 1, 1, 'visible'),
        ('dept_admin', 'project_mgmt', 1, 1, 'visible'),
        ('dept_admin', 'messages', 1, 1, 'visible'),
    ]
    db.executemany("INSERT INTO role_permissions (role, menu_id, can_view, can_edit, field_visibility) VALUES (?,?,?,?,?)", default_menus)

    db.commit()


# ==================== AUTH ====================

@app.get("/")
async def index():
    return FileResponse(str(BASE_DIR / "static" / "index.html"))


@app.post("/api/auth/login")
async def login(username: str = Form(""), password: str = Form("")):
    with get_db() as db:
        u = db.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        ).fetchone()
        if not u:
            raise HTTPException(401, detail="账号或密码错误")
        return {"token": f"tok_{u['id']}", "user": dict(u)}


@app.get("/api/auth/quick-fill")
async def quick_fill():
    return {
        "super_admin": {"username": "admin", "password": "admin123", "name": "周老师"},
        "dept_admin": {"username": "dept_admin", "password": "admin123", "name": "赵老师"},
        "teacher": {"username": "teacher_sun", "password": "admin123", "name": "孙教授"},
        "assistant": {"username": "student_lin", "password": "admin123", "name": "林师兄"},
        "reviewer": {"username": "reviewer_wang", "password": "admin123", "name": "王教授"},
    }


# ==================== DASHBOARD (RBAC) ====================

@app.get("/api/dashboard/stats")
async def dashboard_stats(role: str = "super_admin", user_id: int = 1):
    with get_db() as db:
        p_total = db.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
        p_active = db.execute("SELECT COUNT(*) FROM projects WHERE status='active'").fetchone()[0]
        a_total = db.execute("SELECT COUNT(*) FROM achievements").fetchone()[0]
        f_total = db.execute("SELECT COALESCE(SUM(budget),0) FROM projects").fetchone()[0]
        f_used = db.execute("SELECT COALESCE(SUM(used),0) FROM projects").fetchone()[0]

        base = {
            "total_projects": p_total,
            "active_projects": p_active,
            "total_achievements": a_total,
            "total_funding": f_total,
            "used_funding": f_used,
            "execution_rate": round(f_used / f_total * 100, 1) if f_total else 0,
            "pending_reviews": 12,
            "risk_count": 3,
        }

        # RBAC: role-specific stats
        if role in ("super_admin", "dept_admin"):
            colleges = db.execute("SELECT college, COUNT(*) as cnt FROM projects GROUP BY college").fetchall()
            base["college_breakdown"] = [{"college": c["college"], "count": c["cnt"]} for c in colleges]
            base["yearly_trend"] = [
                {"year": 2022, "papers": 320, "patents": 85, "funding": 6800},
                {"year": 2023, "papers": 415, "patents": 102, "funding": 8200},
                {"year": 2024, "papers": 528, "patents": 138, "funding": 9350},
                {"year": 2025, "papers": 610, "patents": 155, "funding": 10200},
            ]
        else:
            u = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
            if u:
                base["personal_projects"] = db.execute("SELECT COUNT(*) FROM projects WHERE leader_id=?", (user_id,)).fetchone()[0]
                base["team_funding"] = db.execute("SELECT COALESCE(SUM(budget),0) FROM projects WHERE leader_id=?", (user_id,)).fetchone()[0]

        return base


@app.get("/api/dashboard/drill-down")
async def drill_down(college: str = "", metric: str = ""):
    with get_db() as db:
        if metric == "projects":
            rows = db.execute("SELECT * FROM projects WHERE college=? AND status='active'", (college,)).fetchall()
            return [dict(r) for r in rows]
        elif metric == "achievements":
            rows = db.execute("SELECT * FROM achievements WHERE college=?", (college,)).fetchall()
            return [dict(r) for r in rows]
        elif metric == "funding":
            rows = db.execute("SELECT * FROM projects WHERE college=?", (college,)).fetchall()
            return [dict(r) for r in rows]
        return []


# ==================== USERS & ROLES ====================

@app.get("/api/users")
async def list_users():
    with get_db() as db:
        return [dict(u) for u in db.execute("SELECT * FROM users").fetchall()]


@app.get("/api/roles/permissions")
async def get_role_permissions(role: str = "teacher"):
    with get_db() as db:
        perms = db.execute("SELECT * FROM role_permissions WHERE role=?", (role,)).fetchall()
        return [dict(p) for p in perms]


@app.post("/api/roles/permissions/save")
async def save_role_permissions(role: str = Form(""), menu_id: str = Form(""),
                                 can_view: int = Form(1), can_edit: int = Form(0),
                                 field_visibility: str = Form("visible")):
    with get_db() as db:
        existing = db.execute(
            "SELECT id FROM role_permissions WHERE role=? AND menu_id=?",
            (role, menu_id)
        ).fetchone()
        if existing:
            db.execute(
                "UPDATE role_permissions SET can_view=?, can_edit=?, field_visibility=? WHERE role=? AND menu_id=?",
                (can_view, can_edit, field_visibility, role, menu_id)
            )
        else:
            db.execute(
                "INSERT INTO role_permissions (role, menu_id, can_view, can_edit, field_visibility) VALUES (?,?,?,?,?)",
                (role, menu_id, can_view, can_edit, field_visibility)
            )
        db.commit()
    return {"status": "ok"}


# ==================== PROJECTS ====================

@app.get("/api/projects")
async def list_projects():
    with get_db() as db:
        return [dict(p) for p in db.execute("SELECT * FROM projects").fetchall()]


# ==================== ACHIEVEMENTS ====================

@app.get("/api/achievements")
async def list_achievements(
    author: str = "", achv_type: str = "", year_from: int = 0, year_to: int = 9999,
    sort_by: str = "year", sort_dir: str = "desc"
):
    with get_db() as db:
        query = "SELECT * FROM achievements WHERE 1=1"
        params = []
        if author:
            query += " AND author LIKE ?"
            params.append(f"%{author}%")
        if achv_type:
            query += " AND type LIKE ?"
            params.append(f"%{achv_type}%")
        if year_from:
            query += " AND year >= ?"
            params.append(year_from)
        if year_to < 9999:
            query += " AND year <= ?"
            params.append(year_to)
        sort_col = "year" if sort_by not in ("citations", "influence", "year") else sort_by
        sort_d = "DESC" if sort_dir == "desc" else "ASC"
        query += f" ORDER BY {sort_col} {sort_d}"
        return [dict(a) for a in db.execute(query, params).fetchall()]


@app.post("/api/achievements/batch-eval")
async def batch_eval(ids: str = Form("")):
    time.sleep(1.2)
    id_list = [int(x) for x in ids.split(",") if x.strip()]
    return {
        "radar": {
            "学术前沿贡献度": random.randint(85, 98),
            "产业应用潜力": random.randint(65, 88),
            "社会政策效益": random.randint(55, 80),
            "经费产出转化比": random.randint(60, 85),
            "合作网络影响力": random.randint(70, 92),
        },
        "count": len(id_list),
        "report": f"对勾选的 {len(id_list)} 项成果进行了多维语义评估。综合来看，该成果组合在学术前沿贡献度方面表现突出，具有较高的国际影响力。产业应用潜力中等偏上，建议加强与企业的深度合作以提升转化率。"
    }


# ==================== ENTERPRISES & MATCHING ====================

@app.get("/api/enterprises")
async def list_enterprises():
    with get_db() as db:
        return [dict(e) for e in db.execute("SELECT * FROM enterprises").fetchall()]


@app.post("/api/match/achievement")
async def match_achievement(ids: str = Form(""), top_n: int = Form(5)):
    time.sleep(0.6)
    with get_db() as db:
        enterprises = [dict(e) for e in db.execute("SELECT * FROM enterprises").fetchall()]
    matches = [{**e, "score": round(random.uniform(55, 98), 1)} for e in enterprises]
    matches.sort(key=lambda m: m["score"], reverse=True)
    return {"top_matches": matches[:top_n]}


# ==================== DATA SOURCES ====================

@app.get("/api/data-sources")
async def list_data_sources():
    return [
        {"name": "中国知网(CNKI)", "proto": "OAI-PMH", "sync": "全量", "rec": "12,580", "last_sync": "2026-06-13 08:30", "status": "connected"},
        {"name": "Web of Science", "proto": "REST API", "sync": "增量", "rec": "23,410", "last_sync": "2026-06-13 07:45", "status": "connected"},
        {"name": "国家知识产权局专利库", "proto": "REST API", "sync": "增量", "rec": "8,350", "last_sync": "2026-06-12 18:00", "status": "connected"},
        {"name": "校内财务系统中间表(天财)", "proto": "DB Link", "sync": "实时", "rec": "45,200", "last_sync": "2026-06-13 09:00", "status": "delayed"},
        {"name": "学校HR人事管理系统", "proto": "Webhook", "sync": "增量", "rec": "3,200", "last_sync": "2026-06-13 06:00", "status": "connected"},
        {"name": "科研管理系统(旧)", "proto": "DB Link", "sync": "手动", "rec": "45,200", "last_sync": "2026-05-20", "status": "disconnected"},
    ]


# ==================== DOC PARSE ====================

@app.get("/api/doc-parse/fields")
async def get_doc_parse_fields():
    return {
        "standard": [
            {"id": "title", "name": "项目名称", "checked": True},
            {"id": "amount", "name": "合同金额", "checked": True},
            {"id": "party_a", "name": "甲方单位", "checked": True},
            {"id": "sign_date", "name": "签署时间", "checked": True},
            {"id": "abstract", "name": "摘要/概述", "checked": False},
            {"id": "keywords", "name": "关键词", "checked": False},
        ],
        "custom": [
            {"id": "breach_clause", "name": "违约责任条款", "added_by": "孙教授", "added_at": "2026-06-10"},
        ]
    }


@app.post("/api/doc-parse/custom-field")
async def add_custom_field(field_name: str = Form(""), description: str = Form("")):
    return {"status": "ok", "field": {"id": f"custom_{int(time.time())}", "name": field_name, "description": description, "added_by": "当前用户", "added_at": datetime.now().strftime("%Y-%m-%d %H:%M")}}


# ==================== HISTORY & ROLLBACK ====================

@app.get("/api/history")
async def get_history(page: str = "", limit: int = 50):
    with get_db() as db:
        if page:
            rows = db.execute("SELECT * FROM history_log WHERE page=? ORDER BY created_at DESC LIMIT ?", (page, limit)).fetchall()
        else:
            rows = db.execute("SELECT * FROM history_log ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/history/rollback")
async def rollback_history(log_id: int = Form(0)):
    with get_db() as db:
        log = db.execute("SELECT * FROM history_log WHERE id=?", (log_id,)).fetchone()
        if not log:
            raise HTTPException(404, detail="记录不存在")
        snapshot = json.loads(log["snapshot"])
        return {"status": "ok", "snapshot": snapshot, "message": f"已回滚至 {log['created_at']} 的状态"}


@app.post("/api/history/log")
async def add_history(user_id: int = Form(0), user_name: str = Form(""), page: str = Form(""),
                       action: str = Form(""), detail: str = Form(""), snapshot: str = Form("{}")):
    with get_db() as db:
        db.execute(
            "INSERT INTO history_log (user_id, user_name, page, action, detail, snapshot, created_at) VALUES (?,?,?,?,?,?,?)",
            (user_id, user_name, page, action, detail, snapshot, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        db.commit()
    return {"status": "ok"}


# ==================== DELEGATIONS ====================

@app.get("/api/delegations")
async def list_delegations(teacher_id: int = 3):
    with get_db() as db:
        return [dict(d) for d in db.execute(
            "SELECT d.*, u.name as aname FROM delegations d JOIN users u ON d.assistant_id=u.id WHERE d.teacher_id=?",
            (teacher_id,)
        ).fetchall()]


# ==================== EXPENSES (Enhanced) ====================

@app.get("/api/expenses")
async def list_expenses():
    with get_db() as db:
        return [dict(e) for e in db.execute("SELECT * FROM expenses ORDER BY created_at DESC").fetchall()]


@app.post("/api/expenses/submit")
async def submit_expense(
    project_id: int = Form(0), user_id: int = Form(0), amount: float = Form(0),
    category: str = Form(""), reason: str = Form(""), invoice_type: str = Form(""),
    payment_method: str = Form(""), notes: str = Form("")
):
    time.sleep(0.8)
    with get_db() as db:
        db.execute(
            "INSERT INTO expenses (project_id, user_id, amount, category, reason, invoice_type, payment_method, notes, status, ai_confidence, risk_level, created_at) VALUES (?,?,?,?,?,?,?,?,'pending',92.5,'low',?)",
            (project_id, user_id, amount, category, reason, invoice_type, payment_method, notes, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        db.commit()
    return {
        "status": "ok",
        "checks": [
            {"item": "发票抬头校验", "status": "pass", "detail": "发票抬头与项目单位一致"},
            {"item": "预算限额检查", "status": "warning", "detail": f"科目预算剩余额度充足，本次报销金额 ¥{amount:,.0f}"},
            {"item": "发票真伪验证", "status": "pass", "detail": "发票号码在国税系统可查"},
            {"item": "合规性审查", "status": "pass", "detail": "经费使用符合项目预算科目规定"},
        ],
        "overall": "pass"
    }


# ==================== PROPOSALS ====================

@app.post("/api/proposal/review")
async def proposal_review():
    time.sleep(1.0)
    return {
        "checks": [
            {"id": 1, "type": "personnel", "item": "人员限项检查", "status": "pass", "detail": "团队所有成员在研项目无超限"},
            {"id": 2, "type": "qualification", "item": "职称资质检查", "status": "fail", "detail": "讲师A为中级职称，重点项目要求副高级以上", "field_ref": "member_A", "card": "red"},
            {"id": 3, "type": "budget", "item": "预算比例检查", "status": "warning", "detail": "设备费占比22%，超过20%上限", "field_ref": "equipment_cost", "card": "yellow"},
            {"id": 4, "type": "format", "item": "格式规范检查", "status": "pass", "detail": "申报书格式字数均符合要求"},
            {"id": 5, "type": "attachment", "item": "附件完整性", "status": "pass", "detail": "所有必要附件已上传"},
        ],
        "overall": "needs_fix",
    }


@app.get("/api/proposal/replace-candidates")
async def replace_candidates():
    return {
        "candidates": [
            {"name": "赵六", "title": "副教授", "college": "计算机学院", "active_projects": 1, "max_allowed": 3, "match_score": 95, "research_fields": "计算机视觉,医学影像"},
            {"name": "吴明", "title": "教授", "college": "自动化学院", "active_projects": 0, "max_allowed": 3, "match_score": 88, "research_fields": "模式识别,机器学习"},
            {"name": "陈晓东", "title": "教授", "college": "化学化工学院", "active_projects": 1, "max_allowed": 2, "match_score": 62, "research_fields": "钙钛矿,材料计算"},
        ]
    }


@app.get("/api/proposals")
async def list_proposals(user_id: int = 0):
    with get_db() as db:
        if user_id:
            rows = db.execute("SELECT * FROM proposals WHERE user_id=? ORDER BY updated_at DESC", (user_id,)).fetchall()
        else:
            rows = db.execute("SELECT * FROM proposals ORDER BY updated_at DESC").fetchall()
        return [dict(r) for r in rows]


@app.post("/api/proposals/save")
async def save_proposal(
    id: int = Form(0), user_id: int = Form(0), title: str = Form(""),
    proposal_type: str = Form(""), status: str = Form("draft"),
    form_data: str = Form("{}"), file_path: str = Form("")
):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as db:
        if id:
            db.execute(
                "UPDATE proposals SET title=?, proposal_type=?, status=?, form_data=?, file_path=?, updated_at=? WHERE id=?",
                (title, proposal_type, status, form_data, file_path, now, id)
            )
        else:
            cursor = db.execute(
                "INSERT INTO proposals (user_id, title, proposal_type, status, form_data, file_path, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)",
                (user_id, title, proposal_type, status, form_data, file_path, now, now)
            )
            id = cursor.lastrowid
        db.commit()
    return {"status": "ok", "id": id}


@app.delete("/api/proposals/{proposal_id}")
async def delete_proposal(proposal_id: int):
    with get_db() as db:
        db.execute("DELETE FROM proposals WHERE id=?", (proposal_id,))
        db.commit()
    return {"status": "ok"}


# ==================== REVIEWER WORKBENCH ====================

@app.get("/api/reviewer/submissions")
async def reviewer_submissions():
    return [
        {"id": 1, "title": "基于深度学习的医学影像分析研究", "submitter": "孙教授", "college": "计算机学院", "type": "国自然·面上项目", "submitted_at": "2026-06-10", "status": "pending", "ai_score": 87},
        {"id": 2, "title": "碳纤维复合材料轻量化关键技术", "submitter": "李建国", "college": "材料学院", "type": "国家重点研发·课题", "submitted_at": "2026-06-08", "status": "pending", "ai_score": 91},
        {"id": 3, "title": "工业知识图谱与故障诊断系统", "submitter": "王芳", "college": "自动化学院", "type": "省自然·面上项目", "submitted_at": "2026-06-05", "status": "pending", "ai_score": 79},
    ]


@app.post("/api/reviewer/review")
async def submit_review(submission_id: int = Form(0), decision: str = Form(""), score: int = Form(0), comment: str = Form("")):
    time.sleep(0.5)
    return {"status": "ok", "message": f"评审意见已提交：{decision}"}


# ==================== EVAL ====================

@app.post("/api/eval/analyze")
async def eval_analyze():
    time.sleep(1.2)
    return {
        "radar": {
            "学术前沿贡献度": 92, "产业应用潜力": 78, "社会政策效益": 65,
            "经费产出转化比": 72, "合作网络影响力": 85,
        },
        "report": {
            "overview": "该教师在医学影像AI领域具有突出的学术引领力。近五年发表SCI一区论文5篇，总引用超500次，h-index达34。",
            "academic": "核心学术贡献集中在三个方面：(1)提出了基于改进注意力机制的CNN架构；(2)首次将知识蒸馏技术应用于医学影像分割模型压缩；(3)构建了大规模多中心医学影像基准数据集。",
            "industry": "产业转化方面，该教师的病灶检测算法已与深睿医疗开展临床验证合作，在3家三甲医院完成超过10,000例真实数据测试。",
            "suggestion": "(1)建议申报2027年度国家重点研发计划医学影像专项；(2)加强与材料学院李建国教授团队的交叉合作；(3)增加国际合作论文比例；(4)建议成立校级医学AI交叉研究中心。",
        },
    }


# ==================== EXPORT ====================

@app.post("/api/export/xlsx")
async def export_xlsx(fields: str = Form("title,type,year,journal,citations,author"), ids: str = Form(""), format: str = Form("csv")):
    field_list = [f.strip() for f in fields.split(",")]
    id_list = [int(x) for x in ids.split(",") if x.strip()] if ids else []
    output = io.BytesIO()
    output.write('﻿'.encode('utf-8'))
    w = csv.writer(io.TextIOWrapper(output, write_through=False))
    w.writerow(field_list)
    with get_db() as db:
        if id_list:
            placeholders = ",".join("?" * len(id_list))
            rows = db.execute(f"SELECT * FROM achievements WHERE id IN ({placeholders})", id_list).fetchall()
        else:
            rows = db.execute("SELECT * FROM achievements LIMIT 50").fetchall()
        for a in rows:
            w.writerow([a.get(f, "") or "" for f in field_list])
    output.seek(0)
    ext = "csv"
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment;filename=FineLab_{datetime.now().strftime('%Y%m%d')}.{ext}"},
    )


# ==================== PROJECT MANAGEMENT (NEW MODULE) ====================

@app.get("/api/project-mgmt/kanban")
async def project_kanban():
    with get_db() as db:
        projects = [dict(p) for p in db.execute("SELECT * FROM projects WHERE status='active'").fetchall()]
    columns = {
        "立项启动": [p for p in projects if p["used"] < p["budget"] * 0.15],
        "执行中": [p for p in projects if p["used"] >= p["budget"] * 0.15 and p["used"] < p["budget"] * 0.6],
        "中期检查": [p for p in projects if p["used"] >= p["budget"] * 0.6 and p["used"] < p["budget"] * 0.85],
        "结题审计": [p for p in projects if p["used"] >= p["budget"] * 0.85],
    }
    return {"columns": columns}


@app.get("/api/project-mgmt/detail/{project_id}")
async def project_detail(project_id: int):
    with get_db() as db:
        p = db.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if not p:
            raise HTTPException(404, detail="项目不存在")
        return dict(p)


@app.get("/api/project-mgmt/milestones/{project_id}")
async def project_milestones(project_id: int):
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM milestones WHERE project_id=? ORDER BY sort_order",
            (project_id,)
        ).fetchall()
        return [dict(r) for r in rows]


@app.get("/api/project-mgmt/fund-detail/{project_id}")
async def project_fund_detail(project_id: int):
    categories = [
        {"name": "设备费", "budget": 200000, "used": 165000, "locked": 15000},
        {"name": "材料费", "budget": 150000, "used": 98000, "locked": 20000},
        {"name": "差旅费", "budget": 80000, "used": 52000, "locked": 0},
        {"name": "劳务费", "budget": 130000, "used": 85000, "locked": 10000},
        {"name": "版面费", "budget": 60000, "used": 32000, "locked": 5000},
        {"name": "会议费", "budget": 40000, "used": 18000, "locked": 0},
    ]
    total_budget = sum(c["budget"] for c in categories)
    total_used = sum(c["used"] for c in categories)
    for c in categories:
        c["remaining"] = c["budget"] - c["used"] - c["locked"]
    return {"categories": categories, "total_budget": total_budget, "total_used": total_used}


@app.get("/api/project-mgmt/documents/{project_id}")
async def project_documents(project_id: int):
    with get_db() as db:
        docs = db.execute(
            "SELECT * FROM project_documents WHERE project_id=? ORDER BY uploaded_at DESC",
            (project_id,)
        ).fetchall()
        return [dict(d) for d in docs]


@app.get("/api/project-mgmt/document-logs/{project_id}")
async def document_logs(project_id: int):
    with get_db() as db:
        logs = db.execute(
            "SELECT * FROM document_logs WHERE project_id=? ORDER BY created_at DESC LIMIT 30",
            (project_id,)
        ).fetchall()
        return [dict(l) for l in logs]


@app.post("/api/project-mgmt/documents/upload")
async def upload_document(project_id: int = Form(0), uploader_id: int = Form(0),
                           uploader_name: str = Form(""), filename: str = Form(""),
                           file_size: int = Form(0)):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as db:
        db.execute(
            "INSERT INTO project_documents (project_id, filename, file_size, uploader_id, uploader_name, uploaded_at) VALUES (?,?,?,?,?,?)",
            (project_id, filename, file_size, uploader_id, uploader_name, now)
        )
        db.execute(
            "INSERT INTO document_logs (project_id, user_name, action, detail, created_at) VALUES (?,?,?,?,?)",
            (project_id, uploader_name, "upload", f"上传了文件「{filename}」", now)
        )
        db.commit()
    return {"status": "ok"}


@app.delete("/api/project-mgmt/documents/{doc_id}")
async def delete_document(doc_id: int, user_id: int = Query(0)):
    with get_db() as db:
        doc = db.execute("SELECT * FROM project_documents WHERE id=?", (doc_id,)).fetchone()
        if not doc:
            raise HTTPException(404, detail="文件不存在")
        if doc["uploader_id"] != user_id:
            raise HTTPException(403, detail="非文件上传者，无权删除")
        db.execute("DELETE FROM project_documents WHERE id=?", (doc_id,))
        db.execute(
            "INSERT INTO document_logs (project_id, user_name, action, detail, created_at) VALUES (?,?,?,?,?)",
            (doc["project_id"], doc["uploader_name"], "delete", f"删除了文件「{doc['filename']}」", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        db.commit()
    return {"status": "ok"}


# ==================== STARTUP ====================

if __name__ == "__main__":
    import uvicorn, os
    init_db()
    port = int(os.environ.get("PORT", 8005))
    print("\n" + "=" * 60)
    print("  FineLab研帆 V1.0 - 系统5")
    print(f"  http://localhost:{port}")
    print("=" * 60 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
