from datetime import datetime
from sqlalchemy import Column, String, Date, DateTime, Text, Float, Integer, JSON
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class RunRecord(Base):
    __tablename__ = "run_records"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), nullable=False, unique=True, index=True)
    run_type = Column(String(30), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True)
    input_json = Column(JSON)
    config_json = Column(JSON)
    output_json = Column(JSON)
    artifact_json = Column(JSON)
    error_message = Column(Text)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)


class AnalysisRecord(Base):
    __tablename__ = "analysis_records"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), index=True)
    ticker = Column(String(20), nullable=False, index=True)
    trade_date = Column(Date, nullable=False, index=True)
    mode = Column(String(20), nullable=False)
    signals_json = Column(JSON)
    decision_json = Column(JSON)
    report_md = Column(Text)
    input_snapshot_json = Column(JSON)
    model_config_json = Column(JSON)
    data_sources_json = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


class MarketReview(Base):
    __tablename__ = "market_reviews"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), index=True)
    review_date = Column(Date, nullable=False, index=True)
    market = Column(String(10), nullable=False)
    review_md = Column(Text)
    input_snapshot_json = Column(JSON)
    model_config_json = Column(JSON)
    data_sources_json = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


class BacktestResult(Base):
    __tablename__ = "backtest_results"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), index=True)
    ticker = Column(String(20), nullable=False, index=True)
    strategy = Column(String(50), nullable=False)
    period = Column(String(50))
    total_return = Column(Float)
    max_drawdown = Column(Float)
    sharpe_ratio = Column(Float)
    win_rate = Column(Float)
    trade_count = Column(Integer)
    metrics_json = Column(JSON)
    input_snapshot_json = Column(JSON)
    model_config_json = Column(JSON)
    data_sources_json = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


class Watchlist(Base):
    __tablename__ = "watchlist"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, unique=True)
    market = Column(String(10), nullable=False)
    tags = Column(JSON, default=list)
    added_at = Column(DateTime, default=datetime.utcnow)


class MemoryEntry(Base):
    __tablename__ = "memory_entries"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    trade_date = Column(Date, nullable=False)
    situation_text = Column(Text, nullable=False)
    outcome = Column(Text)
    embedding_key = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
