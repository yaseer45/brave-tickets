import os, json, asyncio, threading, io, re
from http.server import BaseHTTPRequestHandler, HTTPServer
def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b"Ticket Bot Alive!")
        def log_message(self,*a): pass
    threading.Thread(target=HTTPServer(("0.0.0.0",port),H).serve_forever,daemon=True).start()
keep_alive()

import discord
from discord.ext import commands
from datetime import datetime

TOKEN = os.getenv("DISCORD_TOKEN")
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="-", intents=intents)

PANEL_ROOM = 1551201826626474044
LOG_ROOM = 1575600973861228695
ADMIN_ROLE = 1550653877282410596
MIDDLE_ROLE = 1556683119984255016
HIGH_ROLE = 1552040939487363203
RAQABA_ROLE = 1550661068718608604
SUPERVISOR_EDIT_ROLE = 1550659678520737792
RAQABA_HEAD_ROLE = ADMIN_ROLE
SUPERVISOR_ROLE = MIDDLE_ROLE
TRANSFER_ROLE = 1580752354981056603

LOGS = {
    "تعويض": 1552720241220391064,
    "سيناريو": 1552720241220391064,
    "طلب رتبة": 1575600973861228695,
    "دعم فني": 1575600973861228695,
    "شكوى": 1578229455594463272,
    "شراء": 1578229455594463272,
    "باند تيم": 1578229455594463272,
}

CATS = {
    "تعويض": 1584890289976246344,
    "دعم فني": 1584891683538210967,
    "سيناريو": 1584899169896636526,
    "شكوى": 1584899566757740585,
    "طلب رتبة": 1584900052864999575,
    "شراء": 1584900052864999575,
    "باند تيم": 1573050539594489926,
}
MENTIONS = {
    "دعم فني": 1550653877282410596,
    "طلب رتبة": 1556683119984255016,
    "سيناريو": 1550659678520737792,
    "شكوى": 1556683119984255016,
    "تعويض": 1550661068718608604,
    "شراء": 1550648463572729906,
    "باند تيم": 1572871865121120296,
}
POINTS_PER_TICKET = {"تعويض":2, "سيناريو":5, "طلب رتبة":2, "شكوى":2, "دعم فني":2, "شراء":2, "باند تيم":2}

FILE="points.json"
RAQABA_FILE="raqaba_points.json"
TICKETS_FILE="tickets.json"
CLAIM_LOCKS = {}
CLAIMED_BY = {}

def get_lock(ch_id):
    if ch_id not in CLAIM_LOCKS:
        CLAIM_LOCKS[ch_id] = asyncio.Lock()
    return CLAIM_LOCKS[ch_id]

def load_tickets():
    try:
        with open(TICKETS_FILE,"r") as f: return json.load(f)
    except: return {}
def save_tickets(d):
    with open(TICKETS_FILE,"w") as f: json.dump(d,f)
def get_ticket_info(ch_id):
    return load_tickets().get(str(ch_id), {})
def set_ticket_info(ch_id, ttype=None, opener=None, claimed=None, clear_claimed_flag=False):
    d = load_tickets()
    info = d.get(str(ch_id), {})
    if ttype is not None: info["type"] = ttype
    if opener is not None: info["opener"] = opener
    if clear_claimed_flag: info["claimed"] = None
    elif claimed is not None: info["claimed"] = claimed
    d[str(ch_id)] = info
    save_tickets(d)
    if clear_claimed_flag:
        CLAIMED_BY.pop(int(ch_id), None)
    elif claimed is not None:
        CLAIMED_BY[int(ch_id)] = int(claimed)

def load():
    try:
        with open(FILE,"r") as f: return json.load(f)
    except: return {}
def save(d):
    with open(FILE,"w") as f: json.dump(d,f)
def add_points(uid, amount):
    d=load(); uid=str(uid); d[uid]=d.get(uid,0)+amount; save(d); return d[uid]
def get_points(uid): return load().get(str(uid),0)

def load_raqaba():
    try:
        with open(RAQABA_FILE,"r") as f: return json.load(f)
    except: return {}
def save_raqaba(d):
    with open(RAQABA_FILE,"w") as f: json.dump(d,f)
def add_raqaba(uid, amount):
    d=load_raqaba(); uid=str(uid); d[uid]=d.get(uid,0)+amount
    if d[uid] < 0: d[uid]=0
    save_raqaba(d); return d[uid]
def get_raqaba(uid): return load_raqaba().get(str(uid),0)

def has_role(m, rid): return rid in [r.id for r in m.roles] or m.guild_permissions.administrator
def is_middle(m): return has_role(m, MIDDLE_ROLE)
def is_admin(m): return has_role(m, ADMIN_ROLE)
def is_supervisor(m): return has_role(m, SUPERVISOR_ROLE)
def is_raqaba_head(m): return has_role(m, RAQABA_HEAD_ROLE)
def is_raqaba(m): return RAQABA_ROLE in [r.id for r in m.roles]
def can_edit_raqaba(m): return SUPERVISOR_EDIT_ROLE in [r.id for r in m.roles] or m.guild_permissions.administrator
def is_only_admin(m): return ADMIN_ROLE in [r.id for r in m.roles] or m.guild_permissions.administrator
def can_claim_raqaba(m):
    roles = [r.id for r in m.roles]
    if RAQABA_ROLE in roles: return True
    if MIDDLE_ROLE in roles: return True
    if SUPERVISOR_EDIT_ROLE in roles: return True
    if ADMIN_ROLE in roles: return True
    if m.guild_permissions.administrator: return True
    return False
# تحويل الاستلام: رتبة التحويل + المشرف + الاداري بس
def can_transfer(m):
    roles = [r.id for r in m.roles]
    if TRANSFER_ROLE in roles: return True
    if SUPERVISOR_EDIT_ROLE in roles: return True
    if ADMIN_ROLE in roles: return True
    if m.guild_permissions.administrator: return True
    return False

def is_ticket_channel(ch):
    try:
        if ch.name and ch.name.startswith("ticket-"): return True
    except: pass
    return False

def get_ttype_from_channel(ch):
    info = get_ticket_info(ch.id)
    if info.get("type"):
        return info["type"]
    try:
        cat_id = ch.category_id if hasattr(ch, "category_id") else None
        if cat_id:
            for k, v in CATS.items():
                if v == cat_id:
                    return k
    except: pass
    topic = ch.topic or ""
    name = ch.name or ""
    for k in POINTS_PER_TICKET:
        if k in topic or k in name:
            return k
    if is_ticket_channel(ch):
        return "تعويض"
    return None

def get_opener_id(ch):
    info = get_ticket_info(ch.id)
    if info.get("opener"):
        return int(info["opener"])
    try:
        topic = ch.topic or ""
        first = topic.split("|")[0]
        uid = first.split("-")[0].strip()
        if uid.isdigit(): return int(uid)
    except: pass
    return None

async def send_log(guild, embed, ttype=None, channel=None, file=None):
    log_id = None
    if channel:
        log_id = channel.id if hasattr(channel, "id") else None
        if log_id:
            ch = guild.get_channel(log_id)
            if ch:
                await ch.send(embed=embed, file=file)
                return
    if ttype and ttype in LOGS:
        log_id = LOGS[ttype]
    else:
        log_id = LOG_ROOM
    ch = guild.get_channel(log_id)
    if ch:
        if file: await ch.send(embed=embed, file=file)
        else: await ch.send(embed=embed)

def get_claimed_old(topic):
    if not topic or "claimed:" not in topic: return None
    try: return int(topic.split("claimed:")[1].split("|")[0])
    except: return None

def remove_claimed(topic):
    if not topic or "claimed:" not in topic: return topic or ""
    parts = topic.split("|")
    parts = [p for p in parts if not p.startswith("claimed:")]
    return "|".join(parts)

def get_claimed_for_channel(ch):
    info = get_ticket_info(ch.id)
    if str(ch.id) in [str(k) for k in load_tickets().keys()]:
        if info.get("claimed"):
            CLAIMED_BY[ch.id] = int(info["claimed"])
            return int(info["claimed"])
        else:
            CLAIMED_BY.pop(ch.id, None)
            return None
    if ch.id in CLAIMED_BY:
        return CLAIMED_BY[ch.id]
    c = get_claimed_old(ch.topic)
    if c:
        CLAIMED_BY[ch.id] = c
        set_ticket_info(ch.id, claimed=c)
    return c

async def set_claimed(ch, user_id):
    CLAIMED_BY[ch.id] = int(user_id)
    set_ticket_info(ch.id, claimed=int(user_id))
    try:
        base = remove_claimed(ch.topic or "")
        await ch.edit(topic=f"{base}|claimed:{user_id}" if base else f"claimed:{user_id}")
    except: pass

async def clear_claimed(ch):
    CLAIMED_BY.pop(ch.id, None)
    set_ticket_info(ch.id, clear_claimed_flag=True)
    try:
        await ch.edit(topic=remove_claimed(ch.topic or ""))
    except: pass

async def force_claim(ch, user_id):
    CLAIMED_BY[ch.id] = int(user_id)
    set_ticket_info(ch.id, claimed=int(user_id))
    try:
        base = remove_claimed(ch.topic or "")
        await ch.edit(topic=f"{base}|claimed:{user_id}" if base else f"claimed:{user_id}")
    except: pass

def count_dashes(text):
    t = text.strip().replace(" ", "").replace("\u200b","").replace("\u200f","")
    if not t: return 0
    if set(t) != {"-"}: return 0
    return len(t)

async def resolve_user(guild, text):
    if not text: return None
    t = text.strip().replace("<@","").replace("<@!","").replace(">","").replace("@","").strip()
    if t.isdigit():
        try: return await bot.fetch_user(int(t))
        except: pass
        m = guild.get_member(int(t))
        if m: return m
    if "#" in t:
        t = t.split("#")[0]
    m = guild.get_member_named(t)
    if m: return m
    t_low = t.lower()
    for m in guild.members:
        if m.name.lower() == t_low or m.display_name.lower() == t_low:
            return m
    for m in guild.members:
        if m.name.lower().startswith(t_low) or m.display_name.lower().startswith(t_low):
            return m
    try:
        async for m in guild.search_members(t, limit=5):
            return m
    except: pass
    return None

async def build_transcript(ch, ttype, opener_id, reason, closer):
    lines = []
    lines.append(f"========== سجل محادثة التذكرة - Brave Town ==========")
    lines.append(f"اسم التذكرة: {ch.name}")
    lines.append(f"نوع التذكرة: {ttype}")
    lines.append(f"صاحب التذكرة: <@{opener_id}> - الايدي: {opener_id}" if opener_id else "صاحب التذكرة: غير معروف")
    claimed = get_claimed_for_channel(ch)
    lines.append(f"اللي كان مستلمها: <@{claimed}> - الايدي: {claimed}" if claimed else "اللي كان مستلمها: محد استلمها")
    lines.append(f"اللي قفلها: {closer} - الايدي: {closer.id}")
    lines.append(f"سبب القفل: {reason}")
    lines.append(f"تاريخ القفل: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    lines.append("="*55)
    lines.append("المحادثة كاملة:")
    lines.append("")
    try:
        async for msg in ch.history(limit=None, oldest_first=True):
            if msg.author.bot and msg.embeds and "معلومات تذكرة" in (msg.embeds[0].title or ""):
                continue
            time = msg.created_at.strftime("%d/%m %H:%M")
            author = f"{msg.author.name} - الايدي: {msg.author.id}"
            content = msg.content or ""
            if msg.embeds:
                for emb in msg.embeds:
                    if emb.title:
                        content += f"\n[عنوان الامبد]: {emb.title}"
                    if emb.description:
                        content += f"\n[نص الامبد]: {emb.description[:800]}"
            if msg.attachments:
                for att in msg.attachments:
                    content += f"\n[مرفق]: {att.url}"
            if not content.strip():
                content = "[رسالة بدون نص - صورة / امبد]"
            lines.append(f"[{time}] {author}: {content}")
    except Exception as e:
        lines.append(f"خطأ بجلب الرسايل: {e}")
    lines.append("")
    lines.append("========== نهاية المحادثة ==========")
    text = "\n".join(lines)
    return discord.File(io.BytesIO(text.encode("utf-8")), filename=f"محادثة-{ch.name}.txt")

class RenameModal(discord.ui.Modal, title="تغيير اسم التذكرة"):
    name = discord.ui.TextInput(label="الاسم الجديد", placeholder="مثال: ticket-yaseer", required=True)
    async def on_submit(self, interaction):
        old = interaction.channel.name
        try: await interaction.channel.edit(name=self.name.value.replace(" ","-")[:90])
        except: pass
        await interaction.response.send_message(f"تم تغيير اسم التذكرة الى `{self.name.value}`", ephemeral=True)
        ttype = get_ttype_from_channel(interaction.channel)
        await send_log(interaction.guild, discord.Embed(title="تغيير اسم تذكرة", description=f"من: `{old}`\nالى: `{self.name.value}`\nبواسطة: {interaction.user.mention}\nالروم: {interaction.channel.mention}", color=0xFFD700), ttype=ttype)

class CloseModal(discord.ui.Modal, title="قفل التذكرة"):
    reason = discord.ui.TextInput(label="سبب القفل؟", placeholder="مثال: تم حل المشكلة", style=discord.TextStyle.paragraph, required=True)
    async def on_submit(self, interaction):
        ch = interaction.channel
        claimed = get_claimed_for_channel(ch)
        opener_id = get_opener_id(ch)
        ttype = get_ttype_from_channel(ch) or "تعويض"
        pts = POINTS_PER_TICKET.get(ttype,2)
        total_txt=""
        if ttype in ["تعويض","سيناريو"]:
            total_txt = "\nنقاط الرقابة انحسبت من `-` فقط"
        elif claimed:
            total = add_points(claimed, pts)
            total_txt = f"\n+{pts} نقطة لـ <@{claimed}> - صار عنده {total} نقطة"
        else:
            total_txt = "\nما فيه مستلم، ما انحسبت نقاط لأحد"
        e = discord.Embed(title="تم قفل التذكرة", description=f"**التذكرة:** {ch.name}\n**النوع:** {ttype}\n**صاحب التذكرة:** <@{opener_id}>\n**اللي كان مستلمها:** <@{claimed}>" if claimed else f"**التذكرة:** {ch.name}\n**النوع:** {ttype}\n**صاحب التذكرة:** <@{opener_id}>\n**اللي كان مستلمها:** محد استلمها", color=0xff0000)
        e.add_field(name="سبب القفل", value=self.reason.value, inline=False)
        e.add_field(name="قفله", value=f"{interaction.user.mention}", inline=True)
        e.add_field(name="النقاط", value=total_txt.strip() or "ما انحسبت نقاط", inline=True)
        e.add_field(name="المحادثة", value="المحادثة كاملة بالملف تحت 👇", inline=False)
        if interaction.guild.banner: e.set_image(url=interaction.guild.banner.url)
        if interaction.guild.icon: e.set_thumbnail(url=interaction.guild.icon.url)
        e.set_footer(text="Brave Town | سجل التكتات")
        transcript_file = await build_transcript(ch, ttype, opener_id, self.reason.value, interaction.user)
        await send_log(interaction.guild, e, ttype=ttype, file=transcript_file)
        if opener_id:
            try:
                opener = await bot.fetch_user(opener_id)
                dm = discord.Embed(title="تم اغلاق تذكرتك", description=f"السيرفر: {interaction.guild.name}\nالتذكرة: {ch.name}\nالنوع: {ttype}\n\nسبب الاغلاق:\n{self.reason.value}\n\nاغلقها: {interaction.user.mention}", color=0xff0000)
                if interaction.guild.banner: dm.set_image(url=interaction.guild.banner.url)
                if interaction.guild.icon: dm.set_thumbnail(url=interaction.guild.icon.url)
                await opener.send(embed=dm)
            except: pass
        await interaction.response.send_message(embed=e)
        CLAIMED_BY.pop(ch.id, None)
        d = load_tickets()
        d.pop(str(ch.id), None)
        save_tickets(d)
        await asyncio.sleep(4)
        try: await ch.delete(reason=self.reason.value)
        except: pass

class SummonModal(discord.ui.Modal, title="استدعاء شخص"):
    user_input = discord.ui.TextInput(label="يوزر الشخص", placeholder="مثال: yaseer او @yaseer او الايدي", required=True)
    msg = discord.ui.TextInput(label="رسالة الاستدعاء", placeholder="مثال: تعال تذكرتك", required=False)
    async def on_submit(self, interaction):
        g = interaction.guild
        user = await resolve_user(g, self.user_input.value)
        if not user:
            return await interaction.response.send_message("ما لقيت الشخص! تأكد من اليوزر وانه بالسيرفر", ephemeral=True)
        em = discord.Embed(title="تم استدعائك الى تذكرة", description=f"السيرفر: {g.name}\nالتذكرة: {interaction.channel.mention}\nمن: {interaction.user.mention}\nالرسالة: {self.msg.value or 'تعال للتذكرة'}", color=0x2a0a5e)
        if g.banner: em.set_image(url=g.banner.url)
        if g.icon: em.set_thumbnail(url=g.icon.url)
        try: await user.send(embed=em)
        except: pass
        await interaction.response.send_message(f"تم استدعاء {user.mention} (`{user.name}`) بالخاص", ephemeral=True)

# تحويل الاستلام
class TransferModal(discord.ui.Modal, title="تحويل استلام الى شخص"):
    user_input = discord.ui.TextInput(label="يوزر الشخص الجديد", placeholder="مثال: yaseer او @yaseer او الايدي", required=True)
    reason = discord.ui.TextInput(label="سبب التحويل", placeholder="مثال: مشغول / طلب منه", style=discord.TextStyle.paragraph, required=True)
    async def on_submit(self, interaction):
        if not can_transfer(interaction.user):
            return await interaction.response.send_message("ما تقدر تحول! بس رتبة التحويل + المشرف يقدرون يحولون", ephemeral=True)
        ch = interaction.channel
        old_claimed = get_claimed_for_channel(ch)
        if not old_claimed:
            return await interaction.response.send_message("محد مستلمها الحين! خله يستلم بـ `-` اول", ephemeral=True)
        new_user = await resolve_user(interaction.guild, self.user_input.value)
        if not new_user:
            return await interaction.response.send_message("ما لقيت الشخص الجديد! تأكد من اليوزر وانه بالسيرفر", ephemeral=True)
        if str(new_user.id) == str(old_claimed):
            return await interaction.response.send_message("هو نفسه اللي مستلمها اصلا!", ephemeral=True)
        if new_user.bot:
            return await interaction.response.send_message("ما تقدر تحول لبوت!", ephemeral=True)
        ttype = get_ttype_from_channel(ch) or "تعويض"
        async with get_lock(ch.id):
            old2 = get_claimed_for_channel(ch)
            if not old2:
                return await interaction.response.send_message("محد مستلمها الحين!", ephemeral=True)
            await force_claim(ch, new_user.id)
            # الرقابة / تعويض و سيناريو: نقل النقطة
            points_txt = ""
            if ttype in ["تعويض","سيناريو"]:
                old_total = add_raqaba(old2, -1)
                new_total = add_raqaba(new_user.id, 1)
                points_txt = f"\n**النقاط:**\n<@{old2}> راحت منه نقطة، صار عنده `{old_total}`\n{new_user.mention} جته نقطة، صار عنده `{new_total}`"
            else:
                points_txt = f"\n**النقاط:** ما تغيرت، التحويل بس ينقل الاستلام"
            e = discord.Embed(title="🔄 تم تحويل الاستلام", description=f"**التكت:** {ch.mention}\n**النوع:** {ttype}\n**من:** <@{old2}>\n**الى:** {new_user.mention}\n**حوله:** {interaction.user.mention}\n**السبب:** {self.reason.value}{points_txt}", color=0x00ccff)
            if interaction.guild.banner: e.set_image(url=interaction.guild.banner.url)
            if interaction.guild.icon: e.set_thumbnail(url=interaction.guild.icon.url)
            e.set_footer(text="Brave Town | تحويل الاستلام")
            await interaction.response.send_message(embed=e)
            await send_log(interaction.guild, discord.Embed(title="تحويل استلام", description=f"التذكرة: {ch.mention}\nالنوع: {ttype}\nمن: <@{old2}>\nالى: {new_user.mention}\nحوله: {interaction.user.mention}\nالسبب: {self.reason.value}{points_txt}", color=0x00ccff), ttype=ttype)

class SettingsView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.select(placeholder="اعدادات التذكرة", custom_id="ticket_settings", options=[
        discord.SelectOption(label="تغيير اسم التذكرة", emoji="✏️", value="rename"),
        discord.SelectOption(label="قفل التذكرة", emoji="🔒", value="close"),
        discord.SelectOption(label="استدعاء شخص", emoji="📩", value="summon"),
        discord.SelectOption(label="استدعاء الوسطى", emoji="📢", value="summon_middle"),
        discord.SelectOption(label="استدعاء العليا", emoji="👑", value="summon_high"),
        discord.SelectOption(label="تحويل استلام الى شخص", emoji="🔄", value="transfer"),
    ])
    async def select(self, interaction, select):
        v = select.values[0]
        if v=="rename": await interaction.response.send_modal(RenameModal())
        elif v=="close": await interaction.response.send_modal(CloseModal())
        elif v=="summon": await interaction.response.send_modal(SummonModal())
        elif v=="transfer":
            if not can_transfer(interaction.user):
                return await interaction.response.send_message("ما تقدر تحول! بس رتبة التحويل + المشرف يقدرون يحولون", ephemeral=True)
            await interaction.response.send_modal(TransferModal())
        elif v=="summon_middle":
            if not is_middle(interaction.user):
                return await interaction.response.send_message("الوسطى وفوق بس!", ephemeral=True)
            await interaction.response.send_message(f"<@&{MIDDLE_ROLE}> تم استدعائكم الى التذكرة {interaction.channel.mention} بواسطة {interaction.user.mention}")
        elif v=="summon_high":
            if not is_middle(interaction.user):
                return await interaction.response.send_message("الوسطى وفوق بس!", ephemeral=True)
            await interaction.response.send_message(f"<@&{HIGH_ROLE}> تم استدعائكم الى التذكرة {interaction.channel.mention} بواسطة {interaction.user.mention}")

class TicketButtons(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="إعدادات التذكرة", style=discord.ButtonStyle.gray, emoji="⚙️", custom_id="btn_settings", row=0)
    async def settings(self, interaction, button):
        await interaction.response.send_message("اختر من القائمة:", view=SettingsView(), ephemeral=True)
    @discord.ui.button(label="الاستلام", style=discord.ButtonStyle.gray, emoji="🎯", custom_id="btn_claim", row=0)
    async def claim(self, interaction, button):
        if not is_only_admin(interaction.user):
            return await interaction.response.send_message("ذا للادارة بس!", ephemeral=True)
        ch = interaction.channel
        async with get_lock(ch.id):
            if get_claimed_for_channel(ch):
                return await interaction.response.send_message("التذكرة مستلمة اصلا!", ephemeral=True)
            await set_claimed(ch, interaction.user.id)
            e = discord.Embed(title="تم استلام التذكرة", description=f"تم استلام التذكرة بواسطة {interaction.user.mention}", color=0x00ff00)
            if interaction.guild.banner: e.set_image(url=interaction.guild.banner.url)
            await interaction.response.send_message(embed=e)
            ttype = get_ttype_from_channel(ch)
            await send_log(interaction.guild, discord.Embed(title="استلام تذكرة", description=f"التذكرة: {ch.mention}\nالنوع: {ttype}\nاستلمها: {interaction.user.mention}", color=0x00ff00), ttype=ttype)
    @discord.ui.button(label="إلغاء الاستلام", style=discord.ButtonStyle.red, emoji="↩️", custom_id="btn_unclaim", row=0)
    async def unclaim(self, interaction, button):
        if not is_only_admin(interaction.user):
            return await interaction.response.send_message("ذا للادارة بس!", ephemeral=True)
        ch = interaction.channel
        claimed = get_claimed_for_channel(ch)
        if not claimed:
            return await interaction.response.send_message("محد مستلمها!", ephemeral=True)
        async with get_lock(ch.id):
            claimed2 = get_claimed_for_channel(ch)
            if not claimed2:
                return await interaction.response.send_message("محد مستلمها!", ephemeral=True)
            await clear_claimed(ch)
            ttype = get_ttype_from_channel(ch)
            await interaction.response.send_message(f"تم الغاء استلام <@{claimed2}> بواسطة الاداري {interaction.user.mention}\nالتكت صار فاضي ويقدر واحد ثاني يستلمه", ephemeral=False)
            await send_log(interaction.guild, discord.Embed(title="الغاء استلام تذكرة (زر - اداري)", description=f"التذكرة: {ch.mention}\nالنوع: {ttype}\nكان مستلمها: <@{claimed2}>\nالغاه: {interaction.user.mention}", color=0xff9900), ttype=ttype)

class OpenModal(discord.ui.Modal):
    def __init__(self, ttype):
        super().__init__(title=f"تكت {ttype}"); self.ttype=ttype
        self.q3 = None
        if ttype=="سيناريو":
            self.q1=discord.ui.TextInput(label="اسم السيناريو؟", required=True)
            self.q2=discord.ui.TextInput(label="العدد + الوقت؟", required=True)
            self.q3=discord.ui.TextInput(label="شرح السيناريو", style=discord.TextStyle.paragraph, required=True)
        elif ttype=="تعويض":
            self.q1=discord.ui.TextInput(label="وش خسرت؟", required=True)
            self.q2=discord.ui.TextInput(label="كيف خسرت؟", required=True)
        elif ttype=="طلب رتبة":
            self.q1=discord.ui.TextInput(label="وش الرتبة؟", required=True)
            self.q2=discord.ui.TextInput(label="ليش نعطيك؟", style=discord.TextStyle.paragraph, required=True)
        elif ttype=="شكوى":
            self.q1=discord.ui.TextInput(label="اسم الاداري / الرقابي؟", required=True)
            self.q2=discord.ui.TextInput(label="وش سوى؟", style=discord.TextStyle.paragraph, required=True)
        elif ttype=="دعم فني":
            self.q1=discord.ui.TextInput(label="وش مشكلتك؟", required=True)
            self.q2=discord.ui.TextInput(label="متى بدت؟", required=True)
            self.q3=discord.ui.TextInput(label="تفاصيل زيادة", style=discord.TextStyle.paragraph, required=False)
        elif ttype=="باند تيم":
            self.q1=discord.ui.TextInput(label="وش السبب؟", placeholder="مثال: انبندت ظلم / ابي فك باند", style=discord.TextStyle.paragraph, required=True)
            self.q2=discord.ui.TextInput(label="معك دليل؟", placeholder="حط رابط الدليل او اشرحه، اذا ما معك اكتب لا", style=discord.TextStyle.paragraph, required=True)
            self.q3=discord.ui.TextInput(label="يوزرك باللعبة / الايدي؟", placeholder="مثال: yaseer - 123456", required=False)
        else:
            self.q1=discord.ui.TextInput(label="وش تبي تشتري؟", required=True)
            self.q2=discord.ui.TextInput(label="طريقة الدفع؟", required=True)
            self.q3=discord.ui.TextInput(label="تفاصيل زيادة", style=discord.TextStyle.paragraph, required=True)
        self.add_item(self.q1); self.add_item(self.q2)
        if self.q3: self.add_item(self.q3)
    async def on_submit(self, interaction):
        g=interaction.guild
        for ch in g.text_channels:
            if ch.topic and f"{interaction.user.id}-{self.ttype}" in ch.topic:
                return await interaction.response.send_message(f"عندك تكت {self.ttype} مفتوح! {ch.mention}", ephemeral=True)
            info = get_ticket_info(ch.id)
            if info.get("opener") == str(interaction.user.id) and info.get("type") == self.ttype:
                return await interaction.response.send_message(f"عندك تكت {self.ttype} مفتوح! {ch.mention}", ephemeral=True)
        cat=g.get_channel(CATS[self.ttype])
        ow={g.default_role: discord.PermissionOverwrite(view_channel=False), interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True), g.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True)}
        mr=g.get_role(MENTIONS[self.ttype])
        if mr: ow[mr]=discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        ch=await g.create_text_channel(name=f"ticket-{interaction.user.name}"[:90], category=cat, overwrites=ow, topic=f"{interaction.user.id}-{self.ttype}")
        set_ticket_info(ch.id, ttype=self.ttype, opener=str(interaction.user.id), clear_claimed_flag=True)
        ans=""
        for c in self.children: ans+=f"**{c.label}:**\n```\n{c.value}\n```\n"
        if self.ttype == "باند تيم":
            desc = f"-# شكوى | اعتراض على باند | طلب فك باند\n\nصاحب التذكرة\n{interaction.user.mention}\n\nرقم التذكرة\n#{ch.id}\n\n{ans}"
        else:
            desc = f"صاحب التذكرة\n{interaction.user.mention}\n\nرقم التذكرة\n#{ch.id}\n\n{ans}"
        e=discord.Embed(title="معلومات تذكرة", description=desc, color=0x2a0a5e)
        if g.banner: e.set_image(url=g.banner.url)
        if g.icon: e.set_thumbnail(url=g.icon.url)
        e.set_footer(text="Brave Town | Brave Town CFW")
        ping=f"<@&{MENTIONS[self.ttype]}> {interaction.user.mention}"
        await ch.send(ping, embed=e, view=TicketButtons())
        await interaction.response.send_message(f"تم تذكرتك انفتحت! {ch.mention}", ephemeral=True)
        await send_log(g, discord.Embed(title=f"تذكرة جديدة - {self.ttype}", description=f"صاحبها: {interaction.user.mention}\nالروم: {ch.mention}\nيمنشن: <@&{MENTIONS[self.ttype]}>", color=0x2a0a5e), ttype=self.ttype)

class PanelView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="الدعم الفني", style=discord.ButtonStyle.gray, emoji="🛠️", custom_id="p_sup", row=0)
    async def e(self,i,b): await i.response.send_modal(OpenModal("دعم فني"))
    @discord.ui.button(label="طلب رتبة", style=discord.ButtonStyle.gray, emoji="⚙️", custom_id="p_rank", row=0)
    async def c(self,i,b): await i.response.send_modal(OpenModal("طلب رتبة"))
    @discord.ui.button(label="طلب تعويض", style=discord.ButtonStyle.gray, emoji="🏷️", custom_id="p_comp", row=0)
    async def b(self,i,b): await i.response.send_modal(OpenModal("تعويض"))
    @discord.ui.button(label="طلب سيناريو", style=discord.ButtonStyle.gray, emoji="🎬", custom_id="p_sce", row=0)
    async def a(self,i,b): await i.response.send_modal(OpenModal("سيناريو"))
    @discord.ui.button(label="شكوى على اداري | رقابي", style=discord.ButtonStyle.gray, emoji="📢", custom_id="p_complaint", row=1)
    async def d(self,i,b): await i.response.send_modal(OpenModal("شكوى"))
    @discord.ui.button(label="شراء", style=discord.ButtonStyle.gray, emoji="🛒", custom_id="p_part", row=1)
    async def f(self,i,b): await i.response.send_modal(OpenModal("شراء"))
    @discord.ui.button(label="باند تيم", style=discord.ButtonStyle.red, emoji="🔨", custom_id="p_ban", row=2)
    async def g(self,i,b): await i.response.send_modal(OpenModal("باند تيم"))

class PointsView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="نقاطي", style=discord.ButtonStyle.blurple, custom_id="pts_me", row=0)
    async def me(self, interaction, button):
        await interaction.response.send_message(f"نقاطك: {get_points(interaction.user.id)} نقطة", ephemeral=True)
    @discord.ui.button(label="نقاط الكل", style=discord.ButtonStyle.gray, custom_id="pts_all", row=0)
    async def all(self, interaction, button):
        d=load()
        if not d: return await interaction.response.send_message("ما فيه نقاط لسا!", ephemeral=True)
        top=sorted(d.items(), key=lambda x: x[1], reverse=True)[:15]
        txt="\n".join([f"**{i+1}.** <@{uid}> - **{pts} نقطة**" for i,(uid,pts) in enumerate(top)])
        e=discord.Embed(title="نقاط الكل - التكتات", description=txt, color=0xFFD700)
        await interaction.response.send_message(embed=e, ephemeral=True)
    @discord.ui.button(label="خصم / اضافة نقاط", style=discord.ButtonStyle.green, custom_id="pts_edit", row=0)
    async def edit(self, interaction, button):
        if not is_middle(interaction.user):
            return await interaction.response.send_message("لازم تكون وسطى وفوق!", ephemeral=True)
        await interaction.response.send_modal(PointsEditModal())

class PointsEditModal(discord.ui.Modal, title="خصم / اضافة نقاط"):
    user_input = discord.ui.TextInput(label="يوزر الشخص", placeholder="مثال: yaseer او @yaseer او الايدي", required=True)
    amount = discord.ui.TextInput(label="كم نقطة؟ - للخصم حط سالب", placeholder="مثال: 5 او -5", required=True)
    reason = discord.ui.TextInput(label="السبب", placeholder="مثال: تعويض", required=False)
    async def on_submit(self, interaction):
        user = await resolve_user(interaction.guild, self.user_input.value)
        if not user:
            return await interaction.response.send_message("ما لقيت الشخص! تأكد من اليوزر", ephemeral=True)
        try: total=add_points(user.id, int(self.amount.value))
        except: return await interaction.response.send_message("الرقم غلط!", ephemeral=True)
        await interaction.response.send_message(f"تم! {user.mention} (`{user.name}`) صار عنده {total} نقطة\nالسبب: {self.reason.value}", ephemeral=True)
        await send_log(interaction.guild, discord.Embed(title="تعديل نقاط", description=f"الشخص: {user.mention}\nالكمية: {self.amount.value}\nالسبب: {self.reason.value}\nبواسطة: {interaction.user.mention}\nصار عنده: {total}", color=0xFFD700))

class RaqabaEditModal(discord.ui.Modal, title="خصم / اضافة نقاط رقابة"):
    user_input = discord.ui.TextInput(label="يوزر الشخص", placeholder="مثال: yaseer او @yaseer", required=True)
    amount = discord.ui.TextInput(label="كم نقطة؟ - للخصم حط سالب", placeholder="مثال: 5 او -5", required=True)
    reason = discord.ui.TextInput(label="السبب", placeholder="مثال: استلام تكت", required=False)
    async def on_submit(self, interaction):
        if not can_edit_raqaba(interaction.user):
            return await interaction.response.send_message("المشرف بس يقدر يضيف ويخصم!", ephemeral=True)
        user = await resolve_user(interaction.guild, self.user_input.value)
        if not user:
            return await interaction.response.send_message("ما لقيت الشخص!", ephemeral=True)
        try: total=add_raqaba(user.id, int(self.amount.value))
        except: return await interaction.response.send_message("الرقم غلط!", ephemeral=True)
        await interaction.response.send_message(f"تم! {user.mention} صار عنده **{total} نقطة رقابة**\nالسبب: {self.reason.value}", ephemeral=True)
        await send_log(interaction.guild, discord.Embed(title="تعديل نقاط رقابة", description=f"الشخص: {user.mention}\nالكمية: {self.amount.value}\nالسبب: {self.reason.value}\nبواسطة: {interaction.user.mention}\nصار عنده: {total}", color=0xFFD700))

class RaqabaView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="نقاطي", style=discord.ButtonStyle.blurple, custom_id="raqaba_me", row=0)
    async def me(self, interaction, button):
        total = get_raqaba(interaction.user.id)
        await interaction.response.send_message(f"{interaction.user.mention} نقاطك من الاستلام: **{total} نقطة رقابة**", ephemeral=True)
    @discord.ui.button(label="نقاط الكل", style=discord.ButtonStyle.gray, custom_id="raqaba_all", row=0)
    async def all(self, interaction, button):
        d = load_raqaba()
        if not d: return await interaction.response.send_message("ما فيه نقاط رقابة لسا!", ephemeral=True)
        top = sorted(d.items(), key=lambda x: x[1], reverse=True)[:15]
        txt = "\n".join([f"**{i+1}.** <@{uid}> - **{pts} نقطة**" for i,(uid,pts) in enumerate(top)])
        await interaction.response.send_message(embed=discord.Embed(title="نقاط الكل - الرقابة (من -)", description=txt, color=0xFFD700), ephemeral=True)
    @discord.ui.button(label="خصم / اضافة نقاط", style=discord.ButtonStyle.green, custom_id="raqaba_edit", row=0)
    async def edit(self, interaction, button):
        if not can_edit_raqaba(interaction.user):
            return await interaction.response.send_message("المشرف بس يقدر يضيف ويخصم!", ephemeral=True)
        await interaction.response.send_modal(RaqabaEditModal())

@bot.command(name="بانل")
async def panel_cmd(ctx):
    if not ctx.author.guild_permissions.administrator: return await ctx.send("ادارة بس!")
    ch=ctx.guild.get_channel(PANEL_ROOM)
    e=discord.Embed(title="Brave Town", description="**Tickets**\nاختر نوع التذكرة من الازرار تحت\nبيفتح لك روم خاص فيك", color=0x2a0a5e)
    if ctx.guild.banner: e.set_image(url=ctx.guild.banner.url)
    if ctx.guild.icon: e.set_thumbnail(url=ctx.guild.icon.url)
    e.set_footer(text="Brave Town CFW")
    await ch.send(embed=e, view=PanelView())
    await ctx.send("تم انرسل البانل")

@bot.command(name="نقاط")
async def points_cmd(ctx):
    if not is_admin(ctx.author):
        return await ctx.send("لازم تكون معك رتبة اداري!")
    e=discord.Embed(title="نقاط التكتات", description="اختر من الازرار تحت:\n\nنقاطي - يطلع نقاطك انت\nنقاط الكل - يطلع توب نقاط الكل\nخصم / اضافة - للوسطى وفوق بس", color=0x2a0a5e)
    if ctx.guild.banner: e.set_image(url=ctx.guild.banner.url)
    if ctx.guild.icon: e.set_thumbnail(url=ctx.guild.icon.url)
    await ctx.send(embed=e, view=PointsView())

@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        await bot.process_commands(message)
        return
    content = message.content.strip()
    ttype = get_ttype_from_channel(message.channel)
    is_ticket = is_ticket_channel(message.channel)
    dash_count = count_dashes(content)
    if dash_count >= 1 and (ttype in ["تعويض","سيناريو"] or is_ticket):
        if ttype is None: ttype = "تعويض"
        if dash_count in [1, 4]:
            if not can_claim_raqaba(message.author):
                await message.channel.send(embed=discord.Embed(title="للرقابة بس!", description=f"{message.author.mention}\n`-` / `----` للرقابة / الوسطى / المشرف فقط", color=0xff0000))
                await bot.process_commands(message); return
            async with get_lock(message.channel.id):
                old_claimed = get_claimed_for_channel(message.channel)
                if old_claimed and str(old_claimed) == str(message.author.id):
                    await message.channel.send(f"{message.author.mention} انت مستلمه اصلا!")
                    await bot.process_commands(message); return
                await force_claim(message.channel, message.author.id)
                total = add_raqaba(message.author.id, 1)
                if old_claimed:
                    desc = f"**المستلم الجديد:** {message.author.mention}\n**اللي كان مستلمه قبل:** <@{old_claimed}>\n**نوع التكت:** {ttype}\n**التكت:** {message.channel.mention}\n\n**🎁 جتك نقطة!**\n**نقاطك الحين:** `{total} نقطة رقابة`"
                    title = "✅ تم استلام التكت - استلام احتياطي"
                else:
                    desc = f"**المستلم:** {message.author.mention}\n**نوع التكت:** {ttype}\n**التكت:** {message.channel.mention}\n\n**🎁 جتك نقطة!**\n**نقاطك الحين:** `{total} نقطة رقابة`"
                    title = "✅ تم استلام التكت"
                e = discord.Embed(title=title, description=desc, color=0x00ff00)
                if message.guild.banner: e.set_image(url=message.guild.banner.url)
                if message.guild.icon: e.set_thumbnail(url=message.guild.icon.url)
                e.set_footer(text="Brave Town | نظام الرقابة - - مربوط مع ----")
                await message.channel.send(embed=e)
                await send_log(message.guild, discord.Embed(title=f"استلام بـ {'-'*dash_count} (مربوط)", description=f"التذكرة: {message.channel.mention}\nالنوع: {ttype}\nكان مستلمها: <@{old_claimed}>\nاستلمها الحين: {message.author.mention}\nصار عنده: {total} نقطة رقابة", color=0x00ff00), ttype=ttype)
            await bot.process_commands(message); return
        if dash_count == 3:
            if not can_edit_raqaba(message.author):
                await message.channel.send(embed=discord.Embed(title="للمشرف بس!", description=f"{message.author.mention}\n`---` للمشرف فقط عشان يلغي استلام الرقابي", color=0xff0000))
                await bot.process_commands(message); return
            claimed = get_claimed_for_channel(message.channel)
            if not claimed:
                await message.channel.send("محد مستلمها!")
                await bot.process_commands(message); return
            async with get_lock(message.channel.id):
                claimed2 = get_claimed_for_channel(message.channel)
                if not claimed2:
                    await message.channel.send("محد مستلمها!")
                    await bot.process_commands(message); return
                await clear_claimed(message.channel)
                total = add_raqaba(claimed2, -1)
                e = discord.Embed(title="↩️ تم الغاء التكت من المشرف", description=f"**اللي كان مستلمه:** <@{claimed2}>\n**اللي الغاه (مشرف):** {message.author.mention}\n**نوع التكت:** {ttype}\n**التكت:** {message.channel.mention}\n\n**💔 راحت منك نقطة!**\n**نقاطك الحين:** `{total} نقطة رقابة`\n\nالتكت صار فاضي، اللي يبي يستلم يكتب `-` وهو مربوط مع `----`", color=0xff0000)
                if message.guild.banner: e.set_image(url=message.guild.banner.url)
                if message.guild.icon: e.set_thumbnail(url=message.guild.icon.url)
                e.set_footer(text="Brave Town | نظام الرقابة")
                await message.channel.send(embed=e)
                await send_log(message.guild, discord.Embed(title="الغاء بـ --- (مشرف)", description=f"التذكرة: {message.channel.mention}\nالنوع: {ttype}\nكان مستلمها: <@{claimed2}>\nالغاه المشرف: {message.author.mention}\nصار عنده: {total} نقطة رقابة", color=0xff0000), ttype=ttype)
            await bot.process_commands(message); return
        if dash_count == 2:
            if not can_claim_raqaba(message.author):
                await message.channel.send(embed=discord.Embed(title="للرقابة بس!", description=f"{message.author.mention}\n`--` للرقابة / الوسطى فقط، والمشرف يلغي بـ `---`", color=0xff0000))
                await bot.process_commands(message); return
            claimed = get_claimed_for_channel(message.channel)
            if not claimed:
                await message.channel.send("محد مستلمها!")
                await bot.process_commands(message); return
            if str(message.author.id) != str(claimed) and not can_edit_raqaba(message.author):
                await message.channel.send("انت مو اللي مستلمها! بس اللي استلم يقدر يلغي بـ `--`، والمشرف يلغي بـ `---`")
                await bot.process_commands(message); return
            async with get_lock(message.channel.id):
                claimed2 = get_claimed_for_channel(message.channel)
                if not claimed2:
                    await message.channel.send("محد مستلمها!")
                    await bot.process_commands(message); return
                if str(message.author.id) != str(claimed2) and not can_edit_raqaba(message.author):
                    await message.channel.send("انت مو اللي مستلمها!")
                    await bot.process_commands(message); return
                await clear_claimed(message.channel)
                total = add_raqaba(claimed2, -1)
                e = discord.Embed(title="↩️ تم الغاء التكت", description=f"**اللي كان مستلمه:** <@{claimed2}>\n**اللي الغاه:** {message.author.mention}\n**نوع التكت:** {ttype}\n**التكت:** {message.channel.mention}\n\n**💔 راحت منك نقطة!**\n**نقاطك الحين:** `{total} نقطة رقابة`\n\nالتكت صار فاضي، اللي يبي يستلم يكتب `-` وهو مربوط مع `----`", color=0xff9900)
                if message.guild.banner: e.set_image(url=message.guild.banner.url)
                if message.guild.icon: e.set_thumbnail(url=message.guild.icon.url)
                e.set_footer(text="Brave Town | نظام الرقابة")
                await message.channel.send(embed=e)
                await send_log(message.guild, discord.Embed(title="الغاء بـ -- (رقابة)", description=f"التذكرة: {message.channel.mention}\nالنوع: {ttype}\nكان مستلمها: <@{claimed2}>\nالغاه: {message.author.mention}\nصار عنده: {total} نقطة رقابة", color=0xff9900), ttype=ttype)
            await bot.process_commands(message); return
    if content == "-الرقابة":
        if not can_claim_raqaba(message.author):
            await message.channel.send(embed=discord.Embed(title="للرقابة بس!", description=f"{message.author.mention}\nهذا الامر للرقابة فقط", color=0xff0000))
            await bot.process_commands(message); return
        e = discord.Embed(title="نقاط الرقابة", description=f"هلا {message.author.mention}\nاختر من الازرار تحت:", color=0x2a0a5e)
        if message.guild.banner: e.set_image(url=message.guild.banner.url)
        if message.guild.icon: e.set_thumbnail(url=message.guild.icon.url)
        await message.channel.send(embed=e, view=RaqabaView())
        await bot.process_commands(message); return
    if content == "-الكل":
        if not can_claim_raqaba(message.author):
            await message.channel.send("للرقابة بس!")
            await bot.process_commands(message); return
        d = load_raqaba()
        if not d:
            await message.channel.send("ما فيه نقاط رقابة لسا!")
            await bot.process_commands(message); return
        top = sorted(d.items(), key=lambda x: x[1], reverse=True)[:15]
        txt = "\n".join([f"**{i+1}.** <@{uid}> - **{pts} نقطة**" for i,(uid,pts) in enumerate(top)])
        await message.channel.send(embed=discord.Embed(title="نقاط الكل - الرقابة (من -)", description=txt, color=0xFFD700))
        await bot.process_commands(message); return
    if content.startswith("-اضافة") or content.startswith("-خصم"):
        if not can_edit_raqaba(message.author):
            await message.channel.send("المشرف بس يقدر يضيف ويخصم!")
            await bot.process_commands(message); return
        parts = content.split()
        if len(parts) < 3:
            await message.channel.send("الطريقة: `-اضافة @يوزر 5` او `-خصم @يوزر 5`")
            await bot.process_commands(message); return
        user = await resolve_user(message.guild, parts[1])
        if not user:
            await message.channel.send("ما لقيت الشخص!")
            await bot.process_commands(message); return
        try: amt = int(parts[2])
        except:
            await message.channel.send("الرقم غلط!")
            await bot.process_commands(message); return
        if content.startswith("-خصم"): amt = -abs(amt)
        else: amt = abs(amt)
        total = add_raqaba(user.id, amt)
        await message.channel.send(f"تم! {user.mention} صار عنده **{total} نقطة رقابة**")
        await send_log(message.guild, discord.Embed(title="تعديل نقاط رقابة", description=f"الشخص: {user.mention}\nالكمية: {amt}\nبواسطة: {message.author.mention}\nصار عنده: {total}", color=0xFFD700))
        await bot.process_commands(message); return
    if content == "-تصفير":
        if not is_raqaba_head(message.author):
            await message.channel.send("مسؤول الرقابة بس يقدر يصفر!")
            await bot.process_commands(message); return
        save_raqaba({})
        await message.channel.send("✅ تم تصفير كل نقاط الرقابة")
        await send_log(message.guild, discord.Embed(title="تصفير نقاط الرقابة", description=f"صفرها: {message.author.mention}", color=0xff0000))
        await bot.process_commands(message); return
    await bot.process_commands(message)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    bot.add_view(PanelView()); bot.add_view(TicketButtons()); bot.add_view(PointsView()); bot.add_view(SettingsView()); bot.add_view(RaqabaView())
bot.run(TOKEN)
