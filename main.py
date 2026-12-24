import os, json, asyncio, threading, io, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timedelta
import requests
import discord
from discord.ext import commands, tasks
def keep_alive():
    port=int(os.environ.get("PORT",10000))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body=b"Combined Bot Alive!"; self.send_response(200); self.send_header("Content-type","text/plain"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_HEAD(self): self.send_response(200); self.send_header("Content-type","text/plain"); self.end_headers()
        def log_message(self,*a): pass
    try:
        server=ThreadingHTTPServer(("0.0.0.0",port),H); threading.Thread(target=server.serve_forever,daemon=True).start(); print(f"Keep alive server running on port {port}")
    except Exception as e: print(f"Keep alive failed: {e}")
keep_alive()
TOKEN=os.getenv("DISCORD_TOKEN"); intents=discord.Intents.all(); bot=commands.Bot(command_prefix="-",intents=intents)
ADMIN_ROLE=1550653877282410596; MIDDLE_ROLE=1556683119984255016; HIGH_ROLE=1552040939487363203
ATT_LOG_ROOM=1584904598693613714; ATT_PANEL_ROOM=1560106106867421235
VOICE_ROOMS=[1555779860234768474,1555779825996660837,1555779775065362533,1555779729859153920,1555779650691665920,1555779695897739345,1555779618550718544,1555779437855907850,1555778970614767759,1555778730184671295,1555777167168901191,1555772652940042290,1555778470615715911]
TICKET_PANEL_ROOM=1551201826626474044; TICKET_LOG_ROOM=1575600973861228695; RAQABA_ROLE=1550661068718608604; SUPERVISOR_EDIT_ROLE=1550659678520737792; TRANSFER_ROLE=1580752354981056603
LOGS={"تعويض":1552720241220391064,"سيناريو":1552720241220391064,"طلب رتبة":1575600973861228695,"دعم فني":1575600973861228695,"شكوى":1578229455594463272,"شراء":1578229455594463272,"باند تيم":1578229455594463272}
CATS={"تعويض":1584890289976246344,"دعم فني":1584891683538210967,"سيناريو":1584899169896636526,"شكوى":1584899566757740585,"طلب رتبة":1584900052864999575,"شراء":1584900052864999575,"باند تيم":1573050539594489926}
MENTIONS={"دعم فني":1550653877282410596,"طلب رتبة":1556683119984255016,"سيناريو":1550659678520737792,"شكوى":1556683119984255016,"تعويض":1550661068718608604,"شراء":1550648463572729906,"باند تيم":1572871865121120296}
POINTS_PER_TICKET={"تعويض":2,"سيناريو":5,"طلب رتبة":2,"شكوى":2,"دعم فني":2,"شراء":2,"باند تيم":2}
SHIFT_FILE="shifts.json"; HOURS_FILE="hours.json"; FILE="points.json"; RAQABA_FILE="raqaba_points.json"; TICKETS_FILE="tickets.json"; CLAIM_LOCKS={}; CLAIMED_BY={}
REDIS_URL=os.getenv("UPSTASH_REDIS_REST_URL",""); REDIS_TOKEN=os.getenv("UPSTASH_REDIS_REST_TOKEN","")
def load_json(p):
    if REDIS_URL and REDIS_TOKEN:
        try:
            r=requests.get(f"{REDIS_URL}/get/{p}",headers={"Authorization":f"Bearer {REDIS_TOKEN}"},timeout=5); data=r.json().get("result")
            return json.loads(data) if data else {}
        except: pass
    try:
        with open(p,"r") as f: return json.load(f)
    except: return {}
def save_json(p,d):
    if REDIS_URL and REDIS_TOKEN:
        try: requests.post(f"{REDIS_URL}/set/{p}",headers={"Authorization":f"Bearer {REDIS_TOKEN}"},data=json.dumps(d),timeout=5); return
        except: pass
    with open(p,"w") as f: json.dump(d,f)
def get_shifts(): return load_json(SHIFT_FILE)
def get_hours(): return load_json(HOURS_FILE)
def load_tickets(): return load_json(TICKETS_FILE)
def save_tickets(d): save_json(TICKETS_FILE,d)
def get_ticket_info(ch_id): return load_tickets().get(str(ch_id),{})
def set_ticket_info(ch_id,ttype=None,opener=None,claimed=None,clear_claimed_flag=False):
    d=load_tickets(); info=d.get(str(ch_id),{})
    if ttype is not None: info["type"]=ttype
    if opener is not None: info["opener"]=opener
    if clear_claimed_flag: info["claimed"]=None
    elif claimed is not None: info["claimed"]=claimed
    d[str(ch_id)]=info; save_tickets(d)
    if clear_claimed_flag: CLAIMED_BY.pop(int(ch_id),None)
    elif claimed is not None: CLAIMED_BY[int(ch_id)]=int(claimed)
def load_points(): return load_json(FILE)
def save_points(d): save_json(FILE,d)
def add_points(uid,amount):
    d=load_points(); uid=str(uid); d[uid]=d.get(uid,0)+amount; save_points(d); return d[uid]
def get_points(uid): return load_points().get(str(uid),0)
def load_raqaba(): return load_json(RAQABA_FILE)
def save_raqaba(d): save_json(RAQABA_FILE,d)
def add_raqaba(uid,amount):
    d=load_raqaba(); uid=str(uid); d[uid]=max(0,d.get(uid,0)+amount); save_raqaba(d); return d[uid]
def get_raqaba(uid): return load_raqaba().get(str(uid),0)
def has_role(m,rid): return rid in [r.id for r in m.roles] or m.guild_permissions.administrator
def is_admin(m): return has_role(m,ADMIN_ROLE)
def is_only_admin(m): return is_admin(m)
def is_middle(m): return has_role(m,MIDDLE_ROLE)
def is_high(m): return has_role(m,HIGH_ROLE)
def is_raqaba_head(m): return has_role(m,ADMIN_ROLE)
def is_raqaba(m): return RAQABA_ROLE in [r.id for r in m.roles]
def can_edit_raqaba(m): return SUPERVISOR_EDIT_ROLE in [r.id for r in m.roles] or m.guild_permissions.administrator
def can_claim_raqaba(m): return RAQABA_ROLE in [r.id for r in m.roles]
def can_transfer(m):
    roles=[r.id for r in m.roles]; return any(x in roles for x in [TRANSFER_ROLE,SUPERVISOR_EDIT_ROLE,ADMIN_ROLE]) or m.guild_permissions.administrator
def fmt(sec):
    sec=int(sec); return f"{sec//3600:02d} : {(sec%3600)//60:02d} : {sec%60:02d}"
def fmt_text(sec):
    sec=int(sec); return f"{sec//3600} ساعة و {(sec%3600)//60} دقيقة و {sec%60} ثانية"
async def send_log_att(guild,embed):
    ch=guild.get_channel(ATT_LOG_ROOM)
    if ch: await ch.send(embed=embed)
async def send_dm(user,embed,view=None):
    try:
        await user.send(embed=embed,view=view) if view else await user.send(embed=embed); return True
    except: return False
async def send_log(guild,embed,ttype=None,channel=None,file=None):
    ch=guild.get_channel(LOGS.get(ttype,TICKET_LOG_ROOM) if ttype else TICKET_LOG_ROOM)
    if ch: await ch.send(embed=embed,file=file) if file else await ch.send(embed=embed)
def save_current_shift(uid):
    shifts=get_shifts()
    if uid not in shifts: return None
    start=datetime.fromisoformat(shifts[uid]); diff=(datetime.now()-start).total_seconds(); del shifts[uid]; save_json(SHIFT_FILE,shifts)
    hours=get_hours(); hours.setdefault(uid,{"total":0,"count":0}); before=hours[uid]["total"]; hours[uid]["total"]+=diff; hours[uid]["count"]+=1; save_json(HOURS_FILE,hours)
    return {"start":start,"diff":diff,"before":before,"after":hours[uid]["total"]}
PENDING_AFK={}
class AwakeView(discord.ui.View):
    def __init__(self,uid): super().__init__(timeout=120); self.uid=uid
    @discord.ui.button(label="صاحي",style=discord.ButtonStyle.gray,emoji="✅",custom_id="awake_btn")
    async def awake(self,interaction,button):
        if interaction.user.id!=self.uid: return await interaction.response.send_message("مو لك!",ephemeral=True)
        PENDING_AFK[self.uid]=True; await interaction.response.send_message("تمام، كمل دوامك ✅",ephemeral=True); self.stop()
class HoursModal(discord.ui.Modal):
    def __init__(self,mode):
        super().__init__(title="اضافة ساعات" if mode=="add" else "خصم ساعات"); self.mode=mode
        self.user_input=discord.ui.TextInput(label="يوزر الشخص",required=True); self.amount=discord.ui.TextInput(label="كم دقيقة؟",required=True); self.reason=discord.ui.TextInput(label="السبب",required=False)
        self.add_item(self.user_input); self.add_item(self.amount); self.add_item(self.reason)
    async def on_submit(self,interaction):
        if not is_middle(interaction.user): return await interaction.response.send_message("الوسطى بس!",ephemeral=True)
        t=self.user_input.value.strip().replace("<@","").replace(">","").replace("!","").replace("@","")
        member=interaction.guild.get_member(int(t)) if t.isdigit() else interaction.guild.get_member_named(t)
        if not member:
            for m in interaction.guild.members:
                if m.name.lower()==t.lower() or m.display_name.lower()==t.lower(): member=m; break
        if not member: return await interaction.response.send_message("ما لقيت الشخص!",ephemeral=True)
        try: mins=int(self.amount.value)
        except: return await interaction.response.send_message("الرقم غلط!",ephemeral=True)
        secs=mins*60 if self.mode=="add" else -mins*60; hours=get_hours(); uid=str(member.id); hours.setdefault(uid,{"total":0,"count":0}); hours[uid]["total"]=max(0,hours[uid]["total"]+secs); save_json(HOURS_FILE,hours)
        await interaction.response.send_message(f"تم! {member.mention} صار عنده **{fmt(hours[uid]['total'])}**",ephemeral=True)
        await send_log_att(interaction.guild,discord.Embed(title="تعديل ساعات",description=f"**الشخص:** {member.mention}\n**الكمية:** {mins} دقيقة\n**بواسطة:** {interaction.user.mention}\n**صار عنده:** {fmt(hours[uid]['total'])}",color=0x1a1a1a))
class AttendanceView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="تسجيل دخول",style=discord.ButtonStyle.gray,emoji="🟢",custom_id="att_login",row=0)
    async def login(self,interaction,button):
        m=interaction.user
        if not is_admin(m): return await interaction.response.send_message("الاداري بس!",ephemeral=True)
        mem=interaction.guild.get_member(m.id)
        if not mem or not mem.voice or not mem.voice.channel or mem.voice.channel.id not in VOICE_ROOMS: return await interaction.response.send_message("لازم تكون داخل روم صوتي حق الادارة!",ephemeral=True)
        shifts=get_shifts(); uid=str(m.id)
        if uid in shifts: return await interaction.response.send_message("انت مداوم اصلا!",ephemeral=True)
        shifts[uid]=datetime.now().isoformat(); save_json(SHIFT_FILE,shifts); now=datetime.now()
        e=discord.Embed(title="BRAVE TOWN  •  بريف تاون",description=f"**👤 الشخص:** {m.mention}\n**🕐 وقت الدخول:** {now.strftime('%d/%m/%Y %H:%M:%S')}\n**🔊 الروم:** {mem.voice.channel.mention}",color=0x1a1a1a)
        if interaction.guild.banner: e.set_image(url=interaction.guild.banner.url)
        e.set_footer(text="Brave Town  •  CFW"); await interaction.response.send_message(embed=e,ephemeral=True)
        await send_dm(m,discord.Embed(title="✅ تم تسجيل دخولك",description=f"**🕐 وقت الدخول:** {now.strftime('%d/%m/%Y %H:%M:%S')}\nكل 10 دقايق بيجيك تنبيه صاحي",color=0x1a1a1a))
        await send_log_att(interaction.guild,discord.Embed(title="🟢 تسجيل دخول",description=f"**👤 الشخص:** {m.mention}\n**🔊 الروم:** {mem.voice.channel.mention}",color=0x1a1a1a))
    @discord.ui.button(label="تسجيل خروج",style=discord.ButtonStyle.gray,emoji="🔴",custom_id="att_logout",row=0)
    async def logout(self,interaction,button):
        m=interaction.user; shifts=get_shifts(); uid=str(m.id)
        if uid not in shifts: return await interaction.response.send_message("انت مو مداوم!",ephemeral=True)
        res=save_current_shift(uid); now=datetime.now()
        e=discord.Embed(title="BRAVE TOWN  •  تم تسجيل خروجك",description=f"**👤 الشخص:** {m.mention}\n**⏱️ قعدت:** {fmt(res['diff'])}\n**🏆 قبل:** {fmt(res['before'])}\n**🏆 بعد:** {fmt(res['after'])}",color=0x1a1a1a)
        if interaction.guild.banner: e.set_image(url=interaction.guild.banner.url)
        await interaction.response.send_message(embed=e,ephemeral=True); await send_dm(m,e)
        await send_log_att(interaction.guild,discord.Embed(title="🔴 تسجيل خروج",description=f"**👤 الشخص:** {m.mention}\n**⏱️ قعد:** {fmt(res['diff'])}\n**🏆 بعد:** {fmt(res['after'])}",color=0x1a1a1a))
    @discord.ui.button(label="التوب",style=discord.ButtonStyle.gray,emoji="🏆",custom_id="att_top",row=0)
    async def top(self,interaction,button):
        hours=get_hours()
        if not hours: return await interaction.response.send_message("ما فيه ساعات لسا!",ephemeral=True)
        top_sorted=sorted(hours.items(),key=lambda x:x[1]["total"],reverse=True)[:10]; lines=["╔══════════════════════════════════╗","║  🏆 توب ساعات الدوام - Brave Town  ║","╠════╦════════════════╦═════════════╣","║ #  ║ الاسم           ║  الوقت       ║","╠════╬════════════════╬═════════════╣"]
        for i,(uid,d) in enumerate(top_sorted,1):
            mem=interaction.guild.get_member(int(uid)); name=(mem.display_name if mem else f"ID:{uid}")[:14]; lines.append(f"║ {i:<2} ║ {name:<14} ║ {fmt(d['total'])} ║")
        lines.append("╚════╩════════════════╩═════════════╝")
        e=discord.Embed(title="BRAVE TOWN  •  التوب",description="```\n"+"\n".join(lines)+"\n```",color=0x1a1a1a)
        if interaction.guild.banner: e.set_image(url=interaction.guild.banner.url)
        await interaction.response.send_message(embed=e,ephemeral=True)
    @discord.ui.button(label="اضافة ساعات",style=discord.ButtonStyle.gray,emoji="➕",custom_id="att_add",row=0)
    async def add(self,interaction,button):
        if not is_middle(interaction.user): return await interaction.response.send_message("الوسطى بس!",ephemeral=True)
        await interaction.response.send_modal(HoursModal("add"))
    @discord.ui.button(label="خصم ساعات",style=discord.ButtonStyle.gray,emoji="➖",custom_id="att_remove",row=0)
    async def rem(self,interaction,button):
        if not is_middle(interaction.user): return await interaction.response.send_message("الوسطى بس!",ephemeral=True)
        await interaction.response.send_modal(HoursModal("remove"))
class TimeoutModal(discord.ui.Modal):
    def __init__(self,target_id,mode):
        super().__init__(title="تايم ميوت" if mode=="timeout" else "دفن"); self.target_id=target_id; self.mode=mode
        self.dur=discord.ui.TextInput(label="كم دقيقة؟",required=True); self.reason=discord.ui.TextInput(label="السبب",required=False); self.add_item(self.dur); self.add_item(self.reason)
    async def on_submit(self,interaction):
        mem=interaction.guild.get_member(self.target_id)
        if not mem: return await interaction.response.send_message("الشخص طلع!",ephemeral=True)
        try: mins=int(self.dur.value); await mem.timeout(timedelta(minutes=mins),reason=self.reason.value or "تايم")
        except: return await interaction.response.send_message("ما قدرت!",ephemeral=True)
        await interaction.response.send_message(f"تم {mem.mention} {mins} دقيقة",ephemeral=True)
class AdminActionsView(discord.ui.View):
    def __init__(self,target_id): super().__init__(timeout=120); self.target_id=target_id
    @discord.ui.button(label="تايم ميوت",style=discord.ButtonStyle.gray,emoji="🔇",custom_id="adm_timeout")
    async def timeout_btn(self,i,b): await i.response.send_modal(TimeoutModal(self.target_id,"timeout"))
    @discord.ui.button(label="دفن",style=discord.ButtonStyle.gray,emoji="⚰️",custom_id="adm_bury")
    async def bury(self,i,b): await i.response.send_modal(TimeoutModal(self.target_id,"bury"))
    @discord.ui.button(label="ديسكونكت",style=discord.ButtonStyle.gray,emoji="🔌",custom_id="adm_disconnect")
    async def disc(self,i,b):
        mem=i.guild.get_member(self.target_id)
        if mem and mem.voice: await mem.move_to(None)
        await i.response.send_message("تم",ephemeral=True)
    @discord.ui.button(label="كيك",style=discord.ButtonStyle.gray,emoji="👢",custom_id="adm_kick")
    async def kick(self,i,b):
        if not is_high(i.user): return await i.response.send_message("العليا بس!",ephemeral=True)
        mem=i.guild.get_member(self.target_id); await mem.kick(); await i.response.send_message("تم كيك",ephemeral=True)
    @discord.ui.button(label="باند",style=discord.ButtonStyle.gray,emoji="🔨",custom_id="adm_ban")
    async def ban(self,i,b):
        if not is_high(i.user): return await i.response.send_message("العليا بس!",ephemeral=True)
        mem=i.guild.get_member(self.target_id); await mem.ban(delete_message_days=0); await i.response.send_message("تم باند",ephemeral=True)
@tasks.loop(minutes=10)
async def afk_check():
    for uid in list(get_shifts().keys()):
        for guild in bot.guilds:
            mem=guild.get_member(int(uid))
            if not mem or not is_admin(mem): continue
            PENDING_AFK[int(uid)]=False
            e=discord.Embed(title="⏰ تنبيه دوام",description=f"{mem.mention} اضغط صاحي خلال دقيقتين",color=0x1a1a1a)
            if guild.banner: e.set_image(url=guild.banner.url)
            if not await send_dm(mem,e,view=AwakeView(int(uid))): continue
            await asyncio.sleep(120)
            if not PENDING_AFK.get(int(uid),False) and uid in get_shifts():
                shifts=get_shifts(); start=datetime.fromisoformat(shifts[uid]); del shifts[uid]; save_json(SHIFT_FILE,shifts)
                try:
                    if mem.voice: await mem.move_to(None)
                except: pass
                await send_dm(mem,discord.Embed(title="❌ تم طردك من الفويس",description="ما ضغطت صاحي، انلغى اخر دخول",color=0x1a1a1a))
                await send_log_att(guild,discord.Embed(title="طرد AFK",description=f"**الشخص:** {mem.mention}",color=0x1a1a1a))
            PENDING_AFK.pop(int(uid),None)
@afk_check.before_loop
async def before_afk(): await bot.wait_until_ready()
@bot.command(name="بانل_دوام")
async def panel_dawam_cmd(ctx):
    if not ctx.author.guild_permissions.administrator: return await ctx.send("ادارة بس!")
    e=discord.Embed(title="BRAVE TOWN  •  بريف تاون",description="**نظام الرقابة**\nسجل دخولك وانت داخل الروم الصوتي",color=0x1a1a1a)
    if ctx.guild.banner: e.set_image(url=ctx.guild.banner.url)
    await ctx.guild.get_channel(ATT_PANEL_ROOM).send(embed=e,view=AttendanceView()); await ctx.send("تم انرسل بانل الدوام")
def get_lock(ch_id): return CLAIM_LOCKS.setdefault(ch_id,asyncio.Lock())
def is_ticket_channel(ch): return bool(ch.name and ch.name.startswith("ticket-"))
def get_ttype_from_channel(ch):
    info=get_ticket_info(ch.id)
    if info.get("type"): return info["type"]
    for k,v in CATS.items():
        if v==getattr(ch,"category_id",None): return k
    for k in POINTS_PER_TICKET:
        if k in (ch.topic or "") or k in (ch.name or ""): return k
    return "تعويض" if is_ticket_channel(ch) else None
def get_opener_id(ch):
    info=get_ticket_info(ch.id)
    if info.get("opener"): return int(info["opener"])
    uid=(ch.topic or "").split("|")[0].split("-")[0].strip(); return int(uid) if uid.isdigit() else None
def remove_claimed(topic): return "|".join([p for p in (topic or "").split("|") if not p.startswith("claimed:")])
def get_claimed_for_channel(ch):
    info=get_ticket_info(ch.id)
    if str(ch.id) in load_tickets():
        if info.get("claimed"): CLAIMED_BY[ch.id]=int(info["claimed"]); return int(info["claimed"])
        CLAIMED_BY.pop(ch.id,None); return None
    return CLAIMED_BY.get(ch.id)
async def set_claimed(ch,user_id):
    CLAIMED_BY[ch.id]=int(user_id); set_ticket_info(ch.id,claimed=int(user_id))
    try:
        base=remove_claimed(ch.topic or ""); await ch.edit(topic=f"{base}|claimed:{user_id}" if base else f"claimed:{user_id}")
    except: pass
async def clear_claimed(ch):
    CLAIMED_BY.pop(ch.id,None); set_ticket_info(ch.id,clear_claimed_flag=True)
    try: await ch.edit(topic=remove_claimed(ch.topic or ""))
    except: pass
async def force_claim(ch,user_id): await set_claimed(ch,user_id)
def count_dashes(text):
    t=text.strip().replace(" ",""); return len(t) if t and set(t)=={"-"} else 0
async def resolve_user(guild,text):
    t=(text or "").strip().replace("<@","").replace("<@!","").replace(">","").replace("@","").strip()
    if t.isdigit():
        m=guild.get_member(int(t))
        if m: return m
        try: return await bot.fetch_user(int(t))
        except: pass
    t=t.split("#")[0]; m=guild.get_member_named(t)
    if m: return m
    for m in guild.members:
        if m.name.lower()==t.lower() or m.display_name.lower()==t.lower(): return m
    for m in guild.members:
        if m.name.lower().startswith(t.lower()): return m
    return None
async def build_transcript(ch,ttype,opener_id,reason,closer):
    lines=[f"سجل محادثة {ch.name}",f"النوع: {ttype}",f"صاحب التذكرة: {opener_id}",f"قفلها: {closer.id}",f"السبب: {reason}",""]
    async for msg in ch.history(limit=None,oldest_first=True):
        lines.append(f"[{msg.created_at.strftime('%d/%m %H:%M')}] {msg.author.name}: {msg.content or '[امبد/صورة]'}")
    return discord.File(io.BytesIO("\n".join(lines).encode()),filename=f"محادثة-{ch.name}.txt")
class RenameModal(discord.ui.Modal,title="تغيير اسم التذكرة"):
    name=discord.ui.TextInput(label="الاسم الجديد",required=True)
    async def on_submit(self,i):
        await i.channel.edit(name=self.name.value.replace(" ","-")[:90]); await i.response.send_message("تم",ephemeral=True)
class CloseModal(discord.ui.Modal,title="قفل التذكرة"):
    reason=discord.ui.TextInput(label="سبب القفل؟",style=discord.TextStyle.paragraph,required=True)
    async def on_submit(self,i):
        ch=i.channel; claimed=get_claimed_for_channel(ch); opener_id=get_opener_id(ch); ttype=get_ttype_from_channel(ch) or "تعويض"
        if ttype not in ["تعويض","سيناريو"] and claimed: add_points(claimed,POINTS_PER_TICKET.get(ttype,2))
        e=discord.Embed(title="تم قفل التذكرة",description=f"**التذكرة:** {ch.name}\n**النوع:** {ttype}\n**صاحبها:** <@{opener_id}>\n**مستلمها:** <@{claimed}>\n**السبب:** {self.reason.value}",color=0xff0000)
        if i.guild.banner: e.set_image(url=i.guild.banner.url)
        await send_log(i.guild,e,ttype=ttype,file=await build_transcript(ch,ttype,opener_id,self.reason.value,i.user))
        await i.response.send_message(embed=e); d=load_tickets(); d.pop(str(ch.id),None); save_tickets(d); await asyncio.sleep(4); await ch.delete()
class SummonModal(discord.ui.Modal,title="استدعاء شخص"):
    user_input=discord.ui.TextInput(label="يوزر الشخص",required=True); msg=discord.ui.TextInput(label="رسالة الاستدعاء",required=False)
    async def on_submit(self,i):
        user=await resolve_user(i.guild,self.user_input.value)
        if not user: return await i.response.send_message("ما لقيته!",ephemeral=True)
        try: await user.send(embed=discord.Embed(title="تم استدعائك الى تذكرة",description=f"{i.channel.mention}\n{self.msg.value or ''}",color=0x2a0a5e))
        except: pass
        await i.response.send_message(f"تم استدعاء {user.mention}",ephemeral=True)
class TransferModal(discord.ui.Modal,title="تحويل استلام الى شخص"):
    user_input=discord.ui.TextInput(label="يوزر الشخص الجديد",required=True); reason=discord.ui.TextInput(label="سبب التحويل",style=discord.TextStyle.paragraph,required=True)
    async def on_submit(self,i):
        if not can_transfer(i.user): return await i.response.send_message("ما تقدر تحول!",ephemeral=True)
        ch=i.channel; old=get_claimed_for_channel(ch); new_user=await resolve_user(i.guild,self.user_input.value)
        if not old or not new_user: return await i.response.send_message("غلط!",ephemeral=True)
        if RAQABA_ROLE not in [r.id for r in new_user.roles]: return await i.response.send_message("التحويل لرقابي بس!",ephemeral=True)
        ttype=get_ttype_from_channel(ch) or "تعويض"
        async with get_lock(ch.id):
            await force_claim(ch,new_user.id); old_total=add_raqaba(old,-2); new_total=add_raqaba(new_user.id,2)
            e=discord.Embed(title="🔄 تم تحويل الاستلام",description=f"**التكت:** {ch.mention}\n**النوع:** {ttype}\n**من:** <@{old}>\n**الى:** {new_user.mention}\n**السبب:** {self.reason.value}\n💔 <@{old}> صار عنده `{old_total}`\n🎁 {new_user.mention} صار عنده `{new_total} نقطة رقابة`",color=0x00ccff)
            if i.guild.banner: e.set_image(url=i.guild.banner.url)
            await i.response.send_message(embed=e); await send_log(i.guild,e,ttype=ttype)
class SettingsView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.select(placeholder="اعدادات التذكرة",custom_id="ticket_settings",options=[discord.SelectOption(label="تغيير اسم التذكرة",emoji="✏️",value="rename"),discord.SelectOption(label="قفل التذكرة",emoji="🔒",value="close"),discord.SelectOption(label="استدعاء شخص",emoji="📩",value="summon"),discord.SelectOption(label="استدعاء الوسطى",emoji="📢",value="summon_middle"),discord.SelectOption(label="استدعاء العليا",emoji="👑",value="summon_high"),discord.SelectOption(label="تحويل استلام الى شخص",emoji="🔄",value="transfer")])
    async def select(self,i,select):
        v=select.values[0]
        if v=="rename": await i.response.send_modal(RenameModal())
        elif v=="close": await i.response.send_modal(CloseModal())
        elif v=="summon": await i.response.send_modal(SummonModal())
        elif v=="transfer": await i.response.send_modal(TransferModal())
        elif v=="summon_middle": await i.response.send_message(f"<@&{MIDDLE_ROLE}> {i.channel.mention}")
        elif v=="summon_high": await i.response.send_message(f"<@&{HIGH_ROLE}> {i.channel.mention}")
class TicketButtons(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="إعدادات التذكرة",style=discord.ButtonStyle.gray,emoji="⚙️",custom_id="btn_settings",row=0)
    async def settings(self,i,b): await i.response.send_message("اختر:",view=SettingsView(),ephemeral=True)
    @discord.ui.button(label="الاستلام",style=discord.ButtonStyle.gray,emoji="🎯",custom_id="btn_claim",row=0)
    async def claim(self,i,b):
        if not can_claim_raqaba(i.user): return await i.response.send_message("للرقابة بس!",ephemeral=True)
        async with get_lock(i.channel.id):
            if get_claimed_for_channel(i.channel): return await i.response.send_message("مستلمة اصلا!",ephemeral=True)
            await set_claimed(i.channel,i.user.id); total=add_raqaba(i.user.id,2); ttype=get_ttype_from_channel(i.channel) or "تعويض"
            e=discord.Embed(title="✅ تم استلام التكت",description=f"**المستلم:** {i.user.mention}\n**نوع التكت:** {ttype}\n**التكت:** {i.channel.mention}\n\n**🎁 جتك نقطتين!**\n**نقاطك الحين:** `{total} نقطة رقابة`",color=0x00ff00)
            if i.guild.banner: e.set_image(url=i.guild.banner.url)
            if i.guild.icon: e.set_thumbnail(url=i.guild.icon.url)
            e.set_footer(text="Brave Town | نظام الرقابة - مربوط مع ----"); await i.response.send_message(embed=e)
    @discord.ui.button(label="إلغاء الاستلام",style=discord.ButtonStyle.red,emoji="↩️",custom_id="btn_unclaim",row=0)
    async def unclaim(self,i,b):
        claimed=get_claimed_for_channel(i.channel)
        if not claimed: return await i.response.send_message("محد مستلمها!",ephemeral=True)
        if str(i.user.id)!=str(claimed) and not can_edit_raqaba(i.user): return await i.response.send_message("انت مو المستلم!",ephemeral=True)
        await clear_claimed(i.channel); total=add_raqaba(claimed,-2); await i.response.send_message(f"تم الغاء <@{claimed}> صار عنده `{total}`")
class OpenModal(discord.ui.Modal):
    def __init__(self,ttype):
        super().__init__(title=f"تكت {ttype}"); self.ttype=ttype; self.q3=None
        if ttype=="سيناريو": self.q1=discord.ui.TextInput(label="اسم السيناريو؟",required=True); self.q2=discord.ui.TextInput(label="العدد + الوقت؟",required=True); self.q3=discord.ui.TextInput(label="شرح السيناريو",style=discord.TextStyle.paragraph,required=True)
        elif ttype=="تعويض": self.q1=discord.ui.TextInput(label="وش خسرت؟",required=True); self.q2=discord.ui.TextInput(label="كيف خسرت؟",required=True)
        elif ttype=="طلب رتبة": self.q1=discord.ui.TextInput(label="وش الرتبة؟",required=True); self.q2=discord.ui.TextInput(label="ليش نعطيك؟",style=discord.TextStyle.paragraph,required=True)
        elif ttype=="شكوى": self.q1=discord.ui.TextInput(label="اسم الاداري / الرقابي؟",required=True); self.q2=discord.ui.TextInput(label="وش سوى؟",style=discord.TextStyle.paragraph,required=True)
        elif ttype=="دعم فني": self.q1=discord.ui.TextInput(label="وش مشكلتك؟",required=True); self.q2=discord.ui.TextInput(label="متى بدت؟",required=True); self.q3=discord.ui.TextInput(label="تفاصيل زيادة",style=discord.TextStyle.paragraph,required=False)
        elif ttype=="باند تيم": self.q1=discord.ui.TextInput(label="وش السبب؟",style=discord.TextStyle.paragraph,required=True); self.q2=discord.ui.TextInput(label="معك دليل؟",style=discord.TextStyle.paragraph,required=True); self.q3=discord.ui.TextInput(label="يوزرك باللعبة / الايدي؟",required=False)
        else: self.q1=discord.ui.TextInput(label="وش تبي تشتري؟",required=True); self.q2=discord.ui.TextInput(label="طريقة الدفع؟",required=True); self.q3=discord.ui.TextInput(label="تفاصيل زيادة",style=discord.TextStyle.paragraph,required=True)
        self.add_item(self.q1); self.add_item(self.q2)
        if self.q3: self.add_item(self.q3)
    async def on_submit(self,i):
        g=i.guild
        for ch in g.text_channels:
            if ch.topic and f"{i.user.id}-{self.ttype}" in ch.topic: return await i.response.send_message(f"عندك تكت مفتوح! {ch.mention}",ephemeral=True)
        ow={g.default_role:discord.PermissionOverwrite(view_channel=False),i.user:discord.PermissionOverwrite(view_channel=True,send_messages=True,read_message_history=True,attach_files=True),g.me:discord.PermissionOverwrite(view_channel=True,send_messages=True,manage_channels=True)}
        mr=g.get_role(MENTIONS[self.ttype])
        if mr: ow[mr]=discord.PermissionOverwrite(view_channel=True,send_messages=True,read_message_history=True)
        ch=await g.create_text_channel(name=f"ticket-{i.user.name}"[:90],category=g.get_channel(CATS[self.ttype]),overwrites=ow,topic=f"{i.user.id}-{self.ttype}")
        set_ticket_info(ch.id,ttype=self.ttype,opener=str(i.user.id),clear_claimed_flag=True)
        ans="".join([f"**{c.label}:**\n```\n{c.value}\n```\n" for c in self.children])
        e=discord.Embed(title="معلومات تذكرة",description=f"صاحب التذكرة\n{i.user.mention}\n\nرقم التذكرة\n#{ch.id}\n\n{ans}",color=0x2a0a5e)
        if g.banner: e.set_image(url=g.banner.url)
        if g.icon: e.set_thumbnail(url=g.icon.url)
        await ch.send(f"<@&{MENTIONS[self.ttype]}> {i.user.mention}",embed=e,view=TicketButtons())
        await i.response.send_message(f"تم تذكرتك انفتحت! {ch.mention}",ephemeral=True)
class PanelView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="الدعم الفني",style=discord.ButtonStyle.gray,emoji="🛠️",custom_id="p_sup",row=0)
    async def e(self,i,b): await i.response.send_modal(OpenModal("دعم فني"))
    @discord.ui.button(label="طلب رتبة",style=discord.ButtonStyle.gray,emoji="⚙️",custom_id="p_rank",row=0)
    async def c(self,i,b): await i.response.send_modal(OpenModal("طلب رتبة"))
    @discord.ui.button(label="طلب تعويض",style=discord.ButtonStyle.gray,emoji="🏷️",custom_id="p_comp",row=0)
    async def b(self,i,b): await i.response.send_modal(OpenModal("تعويض"))
    @discord.ui.button(label="طلب سيناريو",style=discord.ButtonStyle.gray,emoji="🎬",custom_id="p_sce",row=0)
    async def a(self,i,b): await i.response.send_modal(OpenModal("سيناريو"))
    @discord.ui.button(label="شكوى على اداري | رقابي",style=discord.ButtonStyle.gray,emoji="📢",custom_id="p_complaint",row=1)
    async def d(self,i,b): await i.response.send_modal(OpenModal("شكوى"))
    @discord.ui.button(label="شراء",style=discord.ButtonStyle.gray,emoji="🛒",custom_id="p_part",row=1)
    async def f(self,i,b): await i.response.send_modal(OpenModal("شراء"))
    @discord.ui.button(label="باند تيم",style=discord.ButtonStyle.red,emoji="🔨",custom_id="p_ban",row=2)
    async def g(self,i,b): await i.response.send_modal(OpenModal("باند تيم"))
class PointsView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="نقاطي",style=discord.ButtonStyle.blurple,custom_id="pts_me",row=0)
    async def me(self,i,b): await i.response.send_message(f"نقاطك: {get_points(i.user.id)}",ephemeral=True)
    @discord.ui.button(label="نقاط الكل",style=discord.ButtonStyle.gray,custom_id="pts_all",row=0)
    async def all(self,i,b):
        d=load_points(); top=sorted(d.items(),key=lambda x:x[1],reverse=True)[:15]
        await i.response.send_message(embed=discord.Embed(title="نقاط الكل",description="\n".join([f"**{n+1}.** <@{u}> - **{p}**" for n,(u,p) in enumerate(top)]),color=0xFFD700),ephemeral=True)
    @discord.ui.button(label="خصم / اضافة نقاط",style=discord.ButtonStyle.green,custom_id="pts_edit",row=0)
    async def edit(self,i,b): await i.response.send_modal(PointsEditModal())
class PointsEditModal(discord.ui.Modal,title="خصم / اضافة نقاط"):
    user_input=discord.ui.TextInput(label="يوزر الشخص",required=True); amount=discord.ui.TextInput(label="كم نقطة؟",required=True); reason=discord.ui.TextInput(label="السبب",required=False)
    async def on_submit(self,i):
        user=await resolve_user(i.guild,self.user_input.value); total=add_points(user.id,int(self.amount.value)); await i.response.send_message(f"تم {user.mention} {total}",ephemeral=True)
class RaqabaEditModal(discord.ui.Modal,title="خصم / اضافة نقاط رقابة"):
    user_input=discord.ui.TextInput(label="يوزر الشخص",required=True); amount=discord.ui.TextInput(label="كم نقطة؟",required=True); reason=discord.ui.TextInput(label="السبب",required=False)
    async def on_submit(self,i):
        user=await resolve_user(i.guild,self.user_input.value); total=add_raqaba(user.id,int(self.amount.value)); await i.response.send_message(f"تم {user.mention} {total} نقطة رقابة",ephemeral=True)
class RaqabaView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="نقاطي",style=discord.ButtonStyle.blurple,custom_id="raqaba_me",row=0)
    async def me(self,i,b): await i.response.send_message(f"نقاطك: **{get_raqaba(i.user.id)} نقطة رقابة**",ephemeral=True)
    @discord.ui.button(label="نقاط الكل",style=discord.ButtonStyle.gray,custom_id="raqaba_all",row=0)
    async def all(self,i,b):
        d=load_raqaba(); top=sorted(d.items(),key=lambda x:x[1],reverse=True)[:15]
        await i.response.send_message(embed=discord.Embed(title="نقاط الكل - الرقابة",description="\n".join([f"**{n+1}.** <@{u}> - **{p} نقطة**" for n,(u,p) in enumerate(top)]),color=0xFFD700),ephemeral=True)
    @discord.ui.button(label="خصم / اضافة نقاط",style=discord.ButtonStyle.green,custom_id="raqaba_edit",row=0)
    async def edit(self,i,b): await i.response.send_modal(RaqabaEditModal())
@bot.command(name="بانل")
async def panel_cmd(ctx):
    if not ctx.author.guild_permissions.administrator: return await ctx.send("ادارة بس!")
    e=discord.Embed(title="Brave Town",description="**Tickets**\nاختر نوع التذكرة",color=0x2a0a5e)
    if ctx.guild.banner: e.set_image(url=ctx.guild.banner.url)
    await ctx.guild.get_channel(TICKET_PANEL_ROOM).send(embed=e,view=PanelView()); await ctx.send("تم")
@bot.command(name="نقاط")
async def points_cmd(ctx):
    e=discord.Embed(title="نقاط التكتات",description="اختر من الازرار تحت:",color=0x2a0a5e)
    if ctx.guild.banner: e.set_image(url=ctx.guild.banner.url)
    await ctx.send(embed=e,view=PointsView())
@bot.event
async def on_voice_state_update(member,before,after):
    if member.bot: return
    uid=str(member.id)
    if uid not in get_shifts(): return
    if after.channel is None:
        res=save_current_shift(uid)
        if res:
            await send_dm(member,discord.Embed(title="🔴 طلعت من الروم - انحفظ وقتك",description=f"**مجموعك بعد:** {fmt(res['after'])}\n**مجموعك قبل:** {fmt(res['before'])}",color=0x1a1a1a))
            await send_log_att(member.guild,discord.Embed(title="🔴 طلع من الروم",description=f"**الشخص:** {member.mention}\n**بعد:** {fmt(res['after'])}",color=0x1a1a1a))
    elif before.channel and after.channel and before.channel.id!=after.channel.id:
        res=save_current_shift(uid)
        if res:
            try: await member.move_to(None)
            except: pass
            await send_dm(member,discord.Embed(title="🔴 غيرت روم - انحفظ وقتك",description=f"**مجموعك بعد:** {fmt(res['after'])}",color=0x1a1a1a))
            await send_log_att(member.guild,discord.Embed(title="🔴 غير روم",description=f"**الشخص:** {member.mention}",color=0x1a1a1a))
@bot.event
async def on_message(message):
    if message.author.bot or not message.guild: await bot.process_commands(message); return
    content=message.content.strip()
    if content.startswith("-اوامر"):
        parts=content.split()
        if len(parts)>=2 and parts[1].replace("<@","").replace(">","").replace("!","").isdigit():
            mem=message.guild.get_member(int(parts[1].replace("<@","").replace(">","").replace("!","")))
            if mem: await message.channel.send(embed=discord.Embed(title="اوامر الادارة",description=f"**الشخص:** {mem.mention}",color=0x1a1a1a),view=AdminActionsView(mem.id))
        await bot.process_commands(message); return
    ttype=get_ttype_from_channel(message.channel); dash_count=count_dashes(content)
    if dash_count>=1 and (ttype in ["تعويض","سيناريو"] or is_ticket_channel(message.channel)):
        ttype=ttype or "تعويض"
        if dash_count in [1,4]:
            if not can_claim_raqaba(message.author):
                await message.channel.send(embed=discord.Embed(title="للرقابة بس!",description=f"{message.author.mention}\n`-` للرقابة فقط",color=0xff0000)); await bot.process_commands(message); return
            async with get_lock(message.channel.id):
                old=get_claimed_for_channel(message.channel)
                if old and str(old)==str(message.author.id): await message.channel.send("انت مستلمه اصلا!"); await bot.process_commands(message); return
                await force_claim(message.channel,message.author.id); total=add_raqaba(message.author.id,2)
                desc=f"**المستلم:** {message.author.mention}\n" + (f"**اللي كان مستلمه قبل:** <@{old}>\n" if old else "") + f"**نوع التكت:** {ttype}\n**التكت:** {message.channel.mention}\n\n**🎁 جتك نقطتين!**\n**نقاطك الحين:** `{total} نقطة رقابة`"
                e=discord.Embed(title="✅ تم استلام التكت" + (" - استلام احتياطي" if old else ""),description=desc,color=0x00ff00)
                if message.guild.banner: e.set_image(url=message.guild.banner.url)
                if message.guild.icon: e.set_thumbnail(url=message.guild.icon.url)
                e.set_footer(text="Brave Town | نظام الرقابة - مربوط مع ----"); await message.channel.send(embed=e)
                await send_log(message.guild,e,ttype=ttype)
            await bot.process_commands(message); return
        if dash_count in [2,3]:
            if dash_count==3 and not can_edit_raqaba(message.author): await message.channel.send("للمشرف بس!"); await bot.process_commands(message); return
            claimed=get_claimed_for_channel(message.channel)
            if not claimed: await message.channel.send("محد مستلمها!"); await bot.process_commands(message); return
            if dash_count==2 and str(message.author.id)!=str(claimed) and not can_edit_raqaba(message.author): await message.channel.send("انت مو المستلم!"); await bot.process_commands(message); return
            async with get_lock(message.channel.id):
                claimed2=get_claimed_for_channel(message.channel); await clear_claimed(message.channel); total=add_raqaba(claimed2,-2)
                e=discord.Embed(title="↩️ تم الغاء التكت",description=f"**اللي كان مستلمه:** <@{claimed2}>\n**نوع التكت:** {ttype}\n**التكت:** {message.channel.mention}\n\n**💔 راحت منك نقطتين!**\n**نقاطك الحين:** `{total} نقطة رقابة`",color=0xff9900)
                if message.guild.banner: e.set_image(url=message.guild.banner.url)
                e.set_footer(text="Brave Town | نظام الرقابة"); await message.channel.send(embed=e)
            await bot.process_commands(message); return
    if content=="-الرقابة":
        if not can_claim_raqaba(message.author): await message.channel.send("للرقابة بس!")
        else: await message.channel.send(embed=discord.Embed(title="نقاط الرقابة",description="اختر:",color=0x2a0a5e),view=RaqabaView())
        await bot.process_commands(message); return
    if content=="-الكل":
        d=load_raqaba(); top=sorted(d.items(),key=lambda x:x[1],reverse=True)[:15]
        await message.channel.send(embed=discord.Embed(title="نقاط الكل - الرقابة",description="\n".join([f"**{n+1}.** <@{u}> - **{p} نقطة**" for n,(u,p) in enumerate(top)]),color=0xFFD700)); await bot.process_commands(message); return
    if content.startswith("-اضافة") or content.startswith("-خصم"):
        if not can_edit_raqaba(message.author): await message.channel.send("المشرف بس!"); await bot.process_commands(message); return
        parts=content.split(); user=await resolve_user(message.guild,parts[1]) if len(parts)>=3 else None
        if not user: await message.channel.send("الطريقة: `-اضافة @يوزر 5`"); await bot.process_commands(message); return
        amt=int(parts[2]); amt=-abs(amt) if content.startswith("-خصم") else abs(amt); total=add_raqaba(user.id,amt)
        await message.channel.send(f"تم! {user.mention} صار عنده **{total} نقطة رقابة**"); await bot.process_commands(message); return
    if content=="-تصفير":
        if is_raqaba_head(message.author): save_raqaba({}); await message.channel.send("✅ تم تصفير نقاط الرقابة")
        await bot.process_commands(message); return
    await bot.process_commands(message)
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    bot.add_view(PanelView()); bot.add_view(TicketButtons()); bot.add_view(PointsView()); bot.add_view(SettingsView()); bot.add_view(RaqabaView()); bot.add_view(AttendanceView())
    if not afk_check.is_running(): afk_check.start()
bot.run(TOKEN)
