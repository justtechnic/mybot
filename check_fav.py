import asyncio, aiosqlite, os
DB = os.getenv("DB_PATH", "market.db")
async def main():
    async with aiosqlite.connect(DB) as db:
        async with db.execute("SELECT name FROM sqlite_master WHERE type='table'") as cur:
            tables = [r[0] for r in await cur.fetchall()]
        print("Таблицы:", tables)
        if "favorites" in tables:
            async with db.execute("SELECT COUNT(*) FROM favorites") as cur:
                print("Записей в favorites:", (await cur.fetchone())[0])
        else:
            print("❌ favorites НЕТ!")
asyncio.run(main())
