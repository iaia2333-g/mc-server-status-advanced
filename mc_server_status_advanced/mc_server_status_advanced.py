#!/usr/bin/env python3
"""
Minecraft Server Status Checker - Advanced Version
Minecraftサーバーの詳細情報を取得する高機能スクリプト
"""

import sys
import json
import csv
import base64
import argparse
import time
from datetime import datetime
from pathlib import Path
from mcstatus import JavaServer, BedrockServer


class MinecraftServerChecker:
    """Minecraftサーバー情報を取得・管理するクラス"""
    
    def __init__(self, address, server_type='java', timeout=5):
        self.address = address
        self.server_type = server_type.lower()
        self.timeout = timeout
        self.server = None
        self._initialize_server()
    
    def _initialize_server(self):
        """サーバーオブジェクトを初期化"""
        try:
            if self.server_type == 'java':
                self.server = JavaServer.lookup(self.address, timeout=self.timeout)
            elif self.server_type == 'bedrock':
                self.server = BedrockServer.lookup(self.address, timeout=self.timeout)
            else:
                raise ValueError(f"不正なサーバータイプ: {self.server_type}")
        except Exception as e:
            print(f"エラー: サーバーの初期化に失敗しました - {e}")
            sys.exit(1)
    
    def get_status(self):
        """サーバーのステータス情報を取得"""
        try:
            status = self.server.status()
            return self._format_status(status)
        except Exception as e:
            return {"error": str(e), "timestamp": datetime.now().isoformat()}
    
    def get_ping(self):
        """サーバーのPing値のみを取得
        
        注意: 多くのサーバー実装ではping()が失敗するため、
        status()からlatencyを取得します。
        """
        try:
            status = self.server.status()
            return {"latency": status.latency, "timestamp": datetime.now().isoformat()}
        except Exception as e:
            return {"error": str(e), "timestamp": datetime.now().isoformat()}
    
    def get_query(self):
        """サーバーのQuery情報を取得（詳細情報）"""
        if self.server_type != 'java':
            return {"error": "Query機能はJava Editionのみサポートされています"}
        
        try:
            query = self.server.query()
            return self._format_query(query)
        except Exception as e:
            return {"error": str(e), "note": "Queryが有効化されていない可能性があります"}
    
    def _format_status(self, status):
        """ステータス情報を辞書形式に整形"""
        data = {
            "timestamp": datetime.now().isoformat(),
            "address": self.address,
            "server_type": self.server_type,
            "latency": status.latency,
        }
        
        if self.server_type == 'java':
            data.update({
                "version": status.version.name,
                "protocol": status.version.protocol,
                "description": status.description,
                "players": {
                    "online": status.players.online,
                    "max": status.players.max,
                    "sample": [{"name": p.name, "id": p.id} for p in status.players.sample] if status.players.sample else []
                }
            })
            # サーバーアイコンが存在する場合
            if hasattr(status, 'icon') and status.icon:
                data["has_icon"] = True
                data["icon_data"] = status.icon
        
        elif self.server_type == 'bedrock':
            data.update({
                "version": status.version.name,
                "protocol": status.version.protocol,
                "motd": status.motd,
                "map": status.map,
                "gamemode": status.gamemode,
                "players": {
                    "online": status.players_online,
                    "max": status.players_max
                }
            })
        
        return data
    
    def _format_query(self, query):
        """Query情報を辞書形式に整形"""
        return {
            "timestamp": datetime.now().isoformat(),
            "address": self.address,
            "software": {
                "version": query.software.version,
                "brand": query.software.brand,
                "plugins": query.software.plugins
            },
            "players": {
                "online": query.players.online,
                "max": query.players.max,
                "names": query.players.names
            },
            "motd": query.motd,
            "map": query.map
        }
    
    def save_icon(self, output_path="server_icon.png"):
        """サーバーアイコンをPNG画像として保存"""
        if self.server_type != 'java':
            print("アイコン保存機能はJava Editionのみサポートされています")
            return False
        
        try:
            status = self.server.status()
            if hasattr(status, 'icon') and status.icon:
                # Base64データから画像部分を抽出
                icon_data = status.icon.split(',')[1] if ',' in status.icon else status.icon
                icon_bytes = base64.b64decode(icon_data)
                
                with open(output_path, 'wb') as f:
                    f.write(icon_bytes)
                print(f"✓ サーバーアイコンを保存しました: {output_path}")
                return True
            else:
                print("このサーバーにはアイコンが設定されていません")
                return False
        except Exception as e:
            print(f"エラー: アイコンの保存に失敗しました - {e}")
            return False
    
    def display_status(self, data):
        """ステータス情報を見やすく表示"""
        if "error" in data:
            print(f"❌ エラー: {data['error']}")
            return
        
        print(f"\n{'='*60}")
        print(f"サーバー情報: {self.address} ({self.server_type.upper()})")
        print(f"{'='*60}")
        print(f"取得時刻: {data['timestamp']}")
        print(f"応答速度: {data['latency']:.2f}ms")
        
        if self.server_type == 'java':
            print(f"バージョン: {data['version']}")
            print(f"プロトコル: {data['protocol']}")
            print(f"説明文 (MOTD): {data['description']}")
            print(f"プレイヤー数: {data['players']['online']}/{data['players']['max']}")
            
            if data['players']['sample']:
                print(f"\nオンラインプレイヤー:")
                for player in data['players']['sample']:
                    print(f"  • {player['name']}")
            
            if data.get('has_icon'):
                print(f"\n✓ サーバーアイコンが利用可能です")
        
        elif self.server_type == 'bedrock':
            print(f"バージョン: {data['version']}")
            print(f"MOTD: {data['motd']}")
            print(f"マップ名: {data['map']}")
            print(f"ゲームモード: {data['gamemode']}")
            print(f"プレイヤー数: {data['players']['online']}/{data['players']['max']}")
        
        print(f"{'='*60}\n")
    
    def display_query(self, data):
        """Query情報を見やすく表示"""
        if "error" in data:
            print(f"❌ エラー: {data['error']}")
            if "note" in data:
                print(f"   注意: {data['note']}")
            return
        
        print(f"\n{'='*60}")
        print(f"Query情報: {self.address}")
        print(f"{'='*60}")
        print(f"取得時刻: {data['timestamp']}")
        print(f"\nソフトウェア情報:")
        print(f"  バージョン: {data['software']['version']}")
        print(f"  ブランド: {data['software']['brand']}")
        
        if data['software']['plugins']:
            print(f"  プラグイン: {', '.join(data['software']['plugins'])}")
        
        print(f"\nプレイヤー情報:")
        print(f"  オンライン: {data['players']['online']}/{data['players']['max']}")
        
        if data['players']['names']:
            print(f"  プレイヤーリスト:")
            for name in data['players']['names']:
                print(f"    • {name}")
        
        print(f"\nワールド情報:")
        print(f"  MOTD: {data['motd']}")
        print(f"  マップ: {data['map']}")
        print(f"{'='*60}\n")


def save_to_json(data, filename):
    """データをJSONファイルに保存"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✓ データをJSONファイルに保存しました: {filename}")
    except Exception as e:
        print(f"エラー: JSONファイルの保存に失敗しました - {e}")


def save_to_csv(data, filename):
    """データをCSVファイルに保存"""
    try:
        # データをフラット化
        flat_data = flatten_dict(data)
        
        # ファイルが存在するか確認
        file_exists = Path(filename).exists()
        
        with open(filename, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=flat_data.keys())
            
            if not file_exists:
                writer.writeheader()
            
            writer.writerow(flat_data)
        
        print(f"✓ データをCSVファイルに追記しました: {filename}")
    except Exception as e:
        print(f"エラー: CSVファイルの保存に失敗しました - {e}")


def flatten_dict(d, parent_key='', sep='_'):
    """ネストされた辞書をフラット化"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        elif isinstance(v, list):
            items.append((new_key, json.dumps(v, ensure_ascii=False)))
        else:
            items.append((new_key, v))
    return dict(items)


def monitor_server(checker, interval=60, duration=None):
    """サーバーを定期的に監視"""
    print(f"サーバー監視を開始します (間隔: {interval}秒)")
    if duration:
        print(f"監視時間: {duration}秒")
    print("Ctrl+C で終了します\n")
    
    start_time = time.time()
    try:
        while True:
            data = checker.get_status()
            checker.display_status(data)
            
            # 履歴として保存
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_to_json(data, f"monitor_{timestamp}.json")
            
            # 継続時間チェック
            if duration and (time.time() - start_time) >= duration:
                print("指定された監視時間が終了しました")
                break
            
            time.sleep(interval)
    
    except KeyboardInterrupt:
        print("\n監視を終了しました")


def main():
    parser = argparse.ArgumentParser(
        description='Minecraftサーバーの詳細情報を取得する高機能スクリプト',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  # 基本的なステータス取得
  %(prog)s play.hypixel.net
  
  # Query情報を取得
  %(prog)s localhost --query
  
  # JSONファイルに保存
  %(prog)s example.com --json server_status.json
  
  # サーバーアイコンを保存
  %(prog)s play.hypixel.net --save-icon
  
  # サーバーを定期監視（60秒間隔）
  %(prog)s localhost --monitor --interval 60
  
  # Bedrock Editionサーバー
  %(prog)s example.com:19132 --type bedrock
        """
    )
    
    parser.add_argument('address', help='サーバーアドレス (例: play.hypixel.net, localhost:25565)')
    parser.add_argument('--type', '-t', choices=['java', 'bedrock'], default='java',
                        help='サーバータイプ (デフォルト: java)')
    parser.add_argument('--timeout', type=int, default=5,
                        help='タイムアウト時間（秒）(デフォルト: 5)')
    parser.add_argument('--query', '-q', action='store_true',
                        help='Query情報を取得（Java Editionのみ、server.propertiesで有効化が必要）')
    parser.add_argument('--ping', '-p', action='store_true',
                        help='Ping値のみを取得')
    parser.add_argument('--json', '-j', metavar='FILE',
                        help='結果をJSONファイルに保存')
    parser.add_argument('--csv', '-c', metavar='FILE',
                        help='結果をCSVファイルに追記')
    parser.add_argument('--save-icon', '-i', metavar='FILE', nargs='?', const='server_icon.png',
                        help='サーバーアイコンをPNG画像として保存（Java Editionのみ）')
    parser.add_argument('--monitor', '-m', action='store_true',
                        help='サーバーを定期的に監視')
    parser.add_argument('--interval', type=int, default=60,
                        help='監視間隔（秒）(デフォルト: 60)')
    parser.add_argument('--duration', type=int,
                        help='監視継続時間（秒）')
    
    args = parser.parse_args()
    
    # サーバーチェッカーを初期化
    checker = MinecraftServerChecker(args.address, args.type, args.timeout)
    
    # 監視モード
    if args.monitor:
        monitor_server(checker, args.interval, args.duration)
        return
    
    # Pingのみ
    if args.ping:
        data = checker.get_ping()
        if "error" in data:
            print(f"❌ エラー: {data['error']}")
        else:
            print(f"✓ 応答速度: {data['latency']:.2f}ms")
        return
    
    # Query情報
    if args.query:
        data = checker.get_query()
        checker.display_query(data)
        
        if args.json:
            save_to_json(data, args.json)
        if args.csv:
            save_to_csv(data, args.csv)
        return
    
    # 通常のステータス取得
    data = checker.get_status()
    checker.display_status(data)
    
    # アイコン保存
    if args.save_icon:
        checker.save_icon(args.save_icon)
    
    # ファイル保存
    if args.json:
        save_to_json(data, args.json)
    if args.csv:
        save_to_csv(data, args.csv)


if __name__ == "__main__":
    main()
