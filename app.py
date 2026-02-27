import discord
from discord import app_commands
from flask import Flask, jsonify
import threading
import os

TOKEN = os.getenv('TOKEN')
BAN_LIST = {} # { "유저ID": "사유" }
LOG_CHANNELS = {} # { 서버ID: 채널ID }

app = Flask(__name__)

class MyBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.all())
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync() # 글로벌 명령어 동기화

bot = MyBot()

# [명령어: 로그채널 설정]
@bot.tree.command(name="로그채널설정", description="밴 로그가 전송될 채널을 지정합니다.")
@app_commands.checks.has_permissions(administrator=True)
async def set_log_channel(interaction: discord.Interaction, 채널: discord.TextChannel):
    LOG_CHANNELS[interaction.guild_id] = 채널.id
    await interaction.response.send_message(f"✅ 로그 채널이 {채널.mention}으로 설정되었습니다.")

# [명령어: 원격 밴]
@bot.tree.command(name="원격밴", description="로블록스 유저를 차단합니다.")
async def remote_ban(interaction: discord.Interaction, 유저id: str, 사유: str):
    BAN_LIST[유저id] = 사유
    await send_log(interaction.guild_id, "🚫 원격 밴", 유저id, 사유, interaction.user.name)
    await interaction.response.send_message(f"✅ {유저id} 유저를 밴 리스트에 올렸습니다.")

# [명령어: 원격 밴 해제]
@bot.tree.command(name="원격언밴", description="로블록스 유저의 차단을 해제합니다.")
async def remote_unban(interaction: discord.Interaction, 유저id: str):
    if 유저id in BAN_LIST:
        del BAN_LIST[유저id]
        await send_log(interaction.guild_id, "✅ 원격 밴 해제", 유저id, "관리자에 의한 해제", interaction.user.name)
        await interaction.response.send_message(f"✅ {유저id} 유저의 차단을 해제했습니다.")
    else:
        await interaction.response.send_message("❌ 해당 ID는 밴 리스트에 없습니다.")

# 로그 전송 함수
async def send_log(guild_id, title, user_id, reason, admin):
    chan_id = LOG_CHANNELS.get(guild_id)
    if chan_id:
        channel = bot.get_channel(chan_id)
        if channel:
            embed = discord.Embed(title=title, color=0xff0000 if "밴" in title else 0x00ff00)
            embed.add_field(name="유저 ID", value=user_id, inline=True)
            embed.add_field(name="사유", value=reason, inline=True)
            embed.add_field(name="관리자", value=admin, inline=True)
            await channel.send(embed=embed)

@app.route('/get_bans', methods=['GET'])
def get_bans():
    return jsonify(BAN_LIST)

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    bot.run(TOKEN)
