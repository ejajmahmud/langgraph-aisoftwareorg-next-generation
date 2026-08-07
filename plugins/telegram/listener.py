"""
telegram_bot/listener.py
────────────────────────
Telegram bot — receives user messages, enqueues pipeline jobs.

Commands:
  /start              → welcome message + available commands
  /agents             → list all agents with describe()
  /update <agent>     → hot-reload agent prompt/skill
  /status             → last pipeline run summary (from RunLogger)
  /queue              → show job queue state
  /plans              → list pending plan approvals
  /approve <plan_id>  → approve a pending plan and start execution
  /reject <plan_id> [reason] → reject a pending plan
  (any text message)  → enqueue a new pipeline job
"""
import asyncio
import logging

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

import config
from telegram_bot.sender import send_message_async

logger = logging.getLogger(__name__)

# ── Lazy singletons ────────────────────────────────────────────────────────────
_job_queue = None
_pool      = None


def _get_queue():
    global _job_queue
    if _job_queue is None:
        from pipeline_queue.job_queue import PipelineJobQueue
        _job_queue = PipelineJobQueue(max_workers=config.MAX_WORKERS)
    return _job_queue


def _get_pool():
    global _pool
    if _pool is None:
        from agents.pool import AgentPool
        _pool = AgentPool.instance()
    return _pool


# ── /start ─────────────────────────────────────────────────────────────────────
async def _start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 <b>Flutter Agent System v5</b> — Multi-App Pipeline\n\n"
        "📱 Send an app description to build it:\n"
        "<code>Create a todo app with offline sync</code>\n\n"
        "🛠 <b>Commands:</b>\n"
        "  /agents — list all agents + versions\n"
        "  /update &lt;agent&gt; — hot-reload agent prompt/skill\n"
        "  /status — show last run summary\n"
        "  /queue — show job queue state\n"
        "  /plans — list pending plan approvals\n"
        "  /approve &lt;plan_id&gt; — approve a plan\n"
        "  /reject &lt;plan_id&gt; [reason] — reject a plan\n"
        "  /rollback &lt;run_id&gt; — restore project to last backup\n\n"
        "<i>Agents: planner, architect, ba, dev, qa, critic, debug</i>",
        parse_mode="HTML",
    )


# ── /agents ────────────────────────────────────────────────────────────────────
async def _agents_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    pool = _get_pool()
    lines = ["🤖 <b>Agent Registry</b>\n"]
    for info in pool.describe_all():
        lines.append(
            f"<b>{info['name']}</b> v{info['version']}\n"
            f"  Model: <code>{info['model']}</code>"
            + (f" → <code>{info['fallback']}</code>" if info.get("fallback") else "")
            + f"\n  Skill: {info['skill']}\n"
            f"  Prompt: {info['prompt_lines']} lines\n"
        )
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


# ── /update ────────────────────────────────────────────────────────────────────
async def _update_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args   = context.args
    pool   = _get_pool()

    if not args:
        await update.message.reply_text(
            "⚠️ Usage: <code>/update &lt;agent_name&gt;</code> or <code>/update all</code>\n"
            f"Available: {', '.join(pool.names())}",
            parse_mode="HTML",
        )
        return

    target = args[0].lower().strip()
    if target == "all":
        summaries = pool.reload_all()
    elif target in pool.names():
        summaries = [pool.reload(target)]
    else:
        await update.message.reply_text(
            f"❌ Unknown agent: <code>{target}</code>\n"
            f"Available: {', '.join(pool.names())}",
            parse_mode="HTML",
        )
        return

    lines = []
    for r in summaries:
        if r.get("status") == "error":
            lines.append(f"❌ <b>{r.get('agent', target).upper()}</b> — {r.get('error')}")
        else:
            v_note = (
                f"v{r['old_version']} → v{r['new_version']}"
                if r["old_version"] != r["new_version"]
                else f"v{r['new_version']}"
            )
            lines.append(
                f"✅ <b>{r['agent']}</b> — {v_note} | {r['prompt_lines']} prompt lines"
            )

    await update.message.reply_text(
        "🔄 <b>Agent Reload Results</b>\n\n" + "\n".join(lines),
        parse_mode="HTML",
    )


# ── /status ────────────────────────────────────────────────────────────────────
async def _status_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from logger.run_logger import load_runs
    runs = load_runs(log_dir=config.LOG_DIR)

    if not runs:
        await update.message.reply_text("📊 No pipeline runs recorded yet.")
        return

    last  = runs[0]
    steps = "\n".join(
        f"  {'✅' if s.get('status')=='ok' else '❌'} "
        f"{s['agent']} (i{s['iteration']}) — {s['duration_s']}s"
        for s in last.get("steps", [])
    )
    status_icon = {"PASS": "✅", "FAIL": "❌", "MAX_ITERATIONS": "⚠️"}.get(last["status"], "❓")

    await update.message.reply_text(
        f"{status_icon} <b>Last Run:</b> <code>{last.get('run_id','?')}</code>\n\n"
        f"<b>App:</b> {last.get('app_name','—')}\n"
        f"<b>Status:</b> {last.get('status','—')}\n"
        f"<b>Iterations:</b> {last.get('iterations',0)}\n"
        f"<b>QA Score:</b> {last.get('qa_score',0)}/100\n"
        f"<b>Repo:</b> {last.get('repo_url','—')}\n\n"
        f"<b>Steps:</b>\n{steps or '  (none)'}",
        parse_mode="HTML",
    )


# ── /queue ─────────────────────────────────────────────────────────────────────
async def _queue_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q    = _get_queue()
    jobs = q.get_all_jobs()

    status_icons = {
        "PENDING":   "⏳",
        "RUNNING":   "🔄",
        "DONE":      "✅",
        "ERROR":     "❌",
        "CANCELLED": "🚫",
    }

    if not jobs:
        await update.message.reply_text(
            f"📋 <b>Job Queue</b> — 0 jobs\n"
            f"Workers: {config.MAX_WORKERS} | Queue depth: {q.queue_size}",
            parse_mode="HTML",
        )
        return

    lines = [
        f"📋 <b>Job Queue</b> ({len(jobs)} jobs | depth: {q.queue_size})\n"
    ]
    for job in jobs[:10]:  # show last 10
        icon = status_icons.get(job.status.value, "❓")
        score = ""
        if job.result:
            score = f" | QA: {job.result.get('qa_result', {}).get('score', '?')}"
        lines.append(
            f"{icon} <code>{job.job_id}</code> — {job.status.value}{score}\n"
            f"   {job.request[:60]}{'…' if len(job.request) > 60 else ''}"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


# ── /plans ──────────────────────────────────────────────────────────────────────
async def _plans_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """List all pending plan approvals."""
    from control_plane.approval_service import ApprovalService, PENDING
    import json
    svc = ApprovalService(approval_dir=config.APPROVAL_DIR)
    records = []
    for f in sorted(svc.approval_dir.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            records.append(json.loads(f.read_text(encoding="utf-8")))
        except Exception:
            pass

    pending = [r for r in records if r.get("status") == PENDING]
    if not pending:
        await update.message.reply_text(
            "✅ <b>No pending plans.</b> All plans have been approved or rejected.",
            parse_mode="HTML",
        )
        return

    lines = [f"📋 <b>Pending Plans</b> ({len(pending)})\n"]
    for r in pending[:10]:
        lines.append(
            f"• <code>{r['plan_id']}</code> — {r.get('plan', {}).get('app_name', '?')}\n"
            f"  <i>{r['request'][:60]}{'…' if len(r['request']) > 60 else ''}</i>\n"
            f"  Use /approve {r['plan_id']} or /reject {r['plan_id']}"
        )
    await update.message.reply_text("\n\n".join(lines), parse_mode="HTML")


# ── /approve ─────────────────────────────────────────────────────────────────
async def _approve_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/approve <plan_id> — approve a pending plan and start execution."""
    args = context.args
    chat_id = str(update.effective_chat.id)

    if not args:
        await update.message.reply_text(
            "⚠️ Usage: <code>/approve &lt;plan_id&gt;</code>\nUse /plans to see pending plan IDs.",
            parse_mode="HTML",
        )
        return

    plan_id = args[0].strip()
    from control_plane.approval_service import ApprovalService, ApprovalError
    svc = ApprovalService(approval_dir=config.APPROVAL_DIR)
    try:
        record = svc.approve(plan_id, actor=f"telegram:{chat_id}")
    except ApprovalError as e:
        await update.message.reply_text(f"❌ {e}", parse_mode="HTML")
        return

    await update.message.reply_text(
        f"✅ <b>Plan approved:</b> <code>{plan_id}</code>. Pipeline starting…",
        parse_mode="HTML",
    )

    import threading
    def _resume():
        try:
            from control_plane.orchestrator_async import run_pipeline_from_approved_plan
            run_pipeline_from_approved_plan(record, chat_id=chat_id)
        except Exception as exc:
            logger.error("[Telegram/approve] Resume error: %s", exc)
    
    threading.Thread(target=_resume, daemon=True).start()


# ── /reject ─────────────────────────────────────────────────────────────────
async def _reject_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/reject <plan_id> [reason...] — reject a pending plan."""
    args = context.args
    chat_id = str(update.effective_chat.id)

    if not args:
        await update.message.reply_text(
            "⚠️ Usage: <code>/reject &lt;plan_id&gt; [reason]</code>\nUse /plans to see pending plan IDs.",
            parse_mode="HTML",
        )
        return

    plan_id = args[0].strip()
    reason  = " ".join(args[1:]) if len(args) > 1 else ""
    from control_plane.approval_service import ApprovalService, ApprovalError
    svc = ApprovalService(approval_dir=config.APPROVAL_DIR)
    try:
        svc.reject(plan_id, actor=f"telegram:{chat_id}", reason=reason)
    except ApprovalError as e:
        await update.message.reply_text(f"❌ {e}", parse_mode="HTML")
        return

    await update.message.reply_text(
        f"🚫 <b>Plan rejected:</b> <code>{plan_id}</code>"
        + (f"\nReason: {reason}" if reason else ""),
        parse_mode="HTML",
    )


# ── /rollback ─────────────────────────────────────────────────────────────────
async def _rollback_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/rollback <run_id> — restore project to last backup."""
    args    = context.args
    chat_id = str(update.effective_chat.id)

    if not args:
        await update.message.reply_text(
            "⚠️ Usage: <code>/rollback &lt;run_id&gt;</code>\nUse /status to see recent run IDs.",
            parse_mode="HTML",
        )
        return

    run_id = args[0].strip()
    from logger.run_logger import load_run
    from safe_apply.rollback import rollback
    from pathlib import Path

    run = load_run(run_id, config.LOG_DIR)
    if not run:
        await update.message.reply_text(f"❌ Run <code>{run_id}</code> not found.", parse_mode="HTML")
        return

    backup_path = run.get("backup_path", "")
    if not backup_path:
        await update.message.reply_text(
            f"❌ No backup found for run <code>{run_id}</code>.\n"
            "Backup is only created when code exists before a new generation.",
            parse_mode="HTML",
        )
        return

    await update.message.reply_text(
        f"⏪ Rolling back <b>{run.get('app_name','?')}</b> to backup…",
        parse_mode="HTML",
    )

    try:
        result = rollback(
            {"backup_path": backup_path, "project_path": str(config.OUTPUT_DIR / run.get("app_name", ""))},
            actor=f"telegram:{chat_id}",
        )
        await update.message.reply_text(
            f"✅ <b>Rollback complete!</b>\n"
            f"Restored to: <code>{result['restored_to']}</code>\n"
            f"From backup: <code>{result['backup_path']}</code>",
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error("[Telegram/rollback] Error: %s", e)
        await update.message.reply_text(f"❌ Rollback failed: {e}", parse_mode="HTML")


# ── /rate ──────────────────────────────────────────────────────────────────────
async def _rate_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/rate <run_id> <rating_1_to_5> [comment]"""
    args = context.args
    if len(args) < 2:
        await update.message.reply_text("Usage: <code>/rate &lt;run_id&gt; &lt;1-5&gt; [comment]</code>\nExample: <code>/rate 1714471234.123 5 perfect!</code>", parse_mode="HTML")
        return

    run_id = args[0]
    try:
        rating = float(args[1])
        if not (1.0 <= rating <= 5.0):
            raise ValueError()
    except ValueError:
        await update.message.reply_text("Rating must be a number between 1.0 and 5.0.", parse_mode="HTML")
        return

    comment = " ".join(args[2:]) if len(args) > 2 else ""
    
    try:
        from memory.feedback import FeedbackStore
        store = FeedbackStore()
        
        run_data = store.get_summary(run_id)
        if not run_data:
            await update.message.reply_text(f"Run <code>{run_id}</code> not found.", parse_mode="HTML")
            return
            
        agent_outputs = run_data.get("agent_outputs", {})
        fb = store.record(run_id, rating, comment, agent_outputs=agent_outputs)
        
        resp = f"⭐ Rated run <code>{run_id}</code> as <b>{rating}/5</b>."
        if fb.is_positive:
            resp += "\n✅ Marked as a golden example for future context!"
        elif fb.is_negative:
            resp += "\n⚠️ Marked as an anti-pattern to avoid."
            
        await update.message.reply_text(resp, parse_mode="HTML")
        
    except Exception as e:
        logger.error("[Rate] Error recording feedback: %s", e)
        await update.message.reply_text(f"Error saving rating: {e}", parse_mode="HTML")

# ── /stop ──────────────────────────────────────────────────────────────────────
async def _stop_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args
    if len(args) < 1:
        await update.message.reply_text("Usage: `/stop <job_id>`", parse_mode="Markdown")
        return

    job_id = args[0]
    q = _get_queue()
    if q.cancel_job(job_id):
        await update.message.reply_text(f"🛑 Stop signal sent for job `{job_id}`.", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ Job `{job_id}` not found or already finished.", parse_mode="Markdown")

# ── /remove ────────────────────────────────────────────────────────────────────
async def _remove_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args
    if len(args) < 1:
        await update.message.reply_text("Usage: `/remove <job_id>`", parse_mode="Markdown")
        return

    job_id = args[0]
    q = _get_queue()
    if q.remove_job(job_id):
        await update.message.reply_text(f"🗑️ Queue entry `{job_id}` removed.", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ Cannot remove job `{job_id}` (maybe it is running or not found).", parse_mode="Markdown")

# ── /delete ────────────────────────────────────────────────────────────────────
async def _delete_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args
    if len(args) < 1:
        await update.message.reply_text("Usage: `/delete <job_id>` - Permanently delete project and source code.", parse_mode="Markdown")
        return

    import shutil
    import config
    from logger.run_logger import load_run
    
    job_id = args[0]
    deleted = False
    
    # 1. Delete source code if exists
    run_record = load_run(job_id, config.LOG_DIR)
    if run_record:
        app_name = run_record.get("app_name")
        if app_name:
            app_path = config.OUTPUT_DIR / app_name
            if app_path.exists() and app_path.is_dir():
                shutil.rmtree(app_path, ignore_errors=True)
                deleted = True

    # 2. Delete JSON log
    log_file = config.LOG_DIR / f"{job_id}.json"
    if log_file.exists():
        log_file.unlink()
        deleted = True
        
    # 3. Remove from Queue
    try:
        q = _get_queue()
        q.remove_job(job_id)
    except Exception:
        pass

    if deleted:
        await update.message.reply_text(f"⚠️ Project `{job_id}` and its source code have been permanently deleted.", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ Cannot find project `{job_id}` to delete.", parse_mode="Markdown")

# ── /model ─────────────────────────────────────────────────────────────────────
async def _model_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    import config
    args = context.args
    
    valid_modes = ["auto", "local", "gemini"]
    if len(args) < 1 or args[0].lower() not in valid_modes:
        await update.message.reply_text(
            "Usage: `/model <auto|local|gemini>`\n"
            f"Current mode: `{config.GLOBAL_MODEL_MODE}`\n\n"
            "• `auto`: Mix of Gemini (planning) and Local Ollama (coding)\n"
            "• `local`: Force ALL agents to use local Ollama\n"
            "• `gemini`: Force ALL agents to use Gemini Cloud API",
            parse_mode="Markdown"
        )
        return

    new_mode = args[0].lower()
    config.GLOBAL_MODEL_MODE = new_mode
    logger.info("[Telegram] Global Model Mode changed to: %s", new_mode)
    await update.message.reply_text(f"✅ Global Model Mode is now set to: `{new_mode}`", parse_mode="Markdown")


# ── Free-text message → enqueue ────────────────────────────────────────────────
async def _handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_request = update.message.text.strip()
    chat_id      = str(update.effective_chat.id)

    logger.info("Received request from chat %s: %r", chat_id, user_request)

    q   = _get_queue()
    job = await q.push(user_request, chat_id=chat_id)

    await send_message_async(
        f"✅ <b>Job queued!</b>\n\n"
        f"📋 Job ID: <code>{job.job_id}</code>\n"
        f"📱 Request: <i>{user_request}</i>\n"
        f"⏳ Queue depth: {q.queue_size}\n\n"
        f"I'll notify you when the build completes.",
        chat_id=chat_id,
    )


_app_instance = None

def _build_app() -> Application:
    global _app_instance
    if _app_instance is None:
        _app_instance = (
            Application.builder()
            .token(config.TELEGRAM_BOT_TOKEN)
            .build()
        )
        _app_instance.add_handler(CommandHandler("start",   _start))
        _app_instance.add_handler(CommandHandler("agents",  _agents_cmd))
        _app_instance.add_handler(CommandHandler("update",  _update_cmd))
        _app_instance.add_handler(CommandHandler("status",  _status_cmd))
        _app_instance.add_handler(CommandHandler("queue",   _queue_cmd))
        _app_instance.add_handler(CommandHandler("stop",    _stop_cmd))
        _app_instance.add_handler(CommandHandler("remove",  _remove_cmd))
        _app_instance.add_handler(CommandHandler("delete",  _delete_cmd))
        _app_instance.add_handler(CommandHandler("model",   _model_cmd))
        _app_instance.add_handler(CommandHandler("rate",    _rate_cmd))
        _app_instance.add_handler(CommandHandler("plans",    _plans_cmd))
        _app_instance.add_handler(CommandHandler("approve",  _approve_cmd))
        _app_instance.add_handler(CommandHandler("reject",   _reject_cmd))
        _app_instance.add_handler(CommandHandler("rollback", _rollback_cmd))
        _app_instance.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, _handle_message))
    return _app_instance

# ── Bot startup ────────────────────────────────────────────────────────────────
def start_bot() -> None:
    """Build and run the Telegram bot with an integrated job queue."""
    app = _build_app()

    async def _on_startup(application):
        q = _get_queue()
        await q.start()
        logger.info("Job queue started.")

    async def _on_shutdown(application):
        q = _get_queue()
        await q.stop()
        logger.info("Job queue stopped.")

    app.post_init    = _on_startup
    app.post_shutdown = _on_shutdown

    logger.info("Bot is polling… (max_workers=%d)", config.MAX_WORKERS)
    app.run_polling(drop_pending_updates=True)


async def start_bot_async() -> None:
    """Async startup for use in Uvicorn lifespan."""
    app = _build_app()
    await app.initialize()
    q = _get_queue()
    await q.start()
    logger.info("Job queue started (async).")
    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)
    logger.info("Bot is polling (async)...")

async def stop_bot_async() -> None:
    """Async shutdown for use in Uvicorn lifespan."""
    if _app_instance:
        await _app_instance.updater.stop()
        await _app_instance.stop()
        await _app_instance.shutdown()
    q = _get_queue()
    await q.stop()
    logger.info("Job queue stopped (async).")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    start_bot()

