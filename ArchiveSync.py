import json
import os
import time
import shutil
import threading
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime
import glob
from http.server import HTTPServer, BaseHTTPRequestHandler
from mcdreforged.api.command import Literal, Text, Integer, GreedyText, QuotableText, Enum


PLUGIN_METADATA = {
    'id': 'archive_sync',
    'version': '1.0.0',
    'name': 'Archive Sync',
    'description': '建筑与机器档案同步插件',
    'author': 'Novice',
    'link': '',
    'dependencies': {
        'mcdreforged': '>=2.0.0'
    }
}


def generate_cuid():
    """生成类似 CUID 的标识符"""
    return str(uuid.uuid4())


class Archive:
    """建筑档案数据结构"""
    def __init__(
        self,
        id: str,
        title: str,
        description: str,
        coordinates: str,
        dimension: str,
        category: str,
        tags: str,
        images: str,
        authorId: str,
        authorName: str,
        createdAt: str,
        updatedAt: str,
        confirmed: bool = False
    ):
        self.id = id
        self.title = title
        self.description = description
        self.coordinates = coordinates
        self.dimension = dimension
        self.category = category
        self.tags = tags
        self.images = images
        self.authorId = authorId
        self.authorName = authorName
        self.createdAt = createdAt
        self.updatedAt = updatedAt
        self.confirmed = confirmed

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'coordinates': self.coordinates,
            'dimension': self.dimension,
            'category': self.category,
            'tags': self.tags,
            'images': self.images,
            'authorId': self.authorId,
            'authorName': self.authorName,
            'createdAt': self.createdAt,
            'updatedAt': self.updatedAt,
            'confirmed': self.confirmed
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'Archive':
        return Archive(
            id=data.get('id', generate_cuid()),
            title=data.get('title', ''),
            description=data.get('description', ''),
            coordinates=data.get('coordinates', ''),
            dimension=data.get('dimension', 'OVERWORLD'),
            category=data.get('category', 'OTHERS'),
            tags=data.get('tags', '[]'),
            images=data.get('images', '[]'),
            authorId=data.get('authorId', ''),
            authorName=data.get('authorName', ''),
            createdAt=data.get('createdAt', datetime.now().isoformat()),
            updatedAt=data.get('updatedAt', datetime.now().isoformat()),
            confirmed=data.get('confirmed', False)
        )


class ArchiveStorage:
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.archives_file = os.path.join(data_dir, 'archives.json')
        self.archives: Dict[str, Archive] = {}
        self._load()

    def _load(self):
        if os.path.exists(self.archives_file):
            try:
                with open(self.archives_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for archive_data in data.get('archives', []):
                        archive = Archive.from_dict(archive_data)
                        self.archives[archive.id] = archive
            except Exception as e:
                print(f'加载档案失败: {e}')
                self.archives = {}

    def _save(self):
        os.makedirs(self.data_dir, exist_ok=True)
        data = {
            'archives': [a.to_dict() for a in self.archives.values()]
        }
        with open(self.archives_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def create_archive(
        self,
        title: str,
        description: str,
        x: int,
        y: int,
        z: int,
        dimension: str,
        category: str,
        tags: List[str],
        authorName: str,
        authorId: str = None
    ) -> Archive:
        now = datetime.now().isoformat()
        archive = Archive(
            id=generate_cuid(),
            title=title,
            description=description,
            coordinates=f'x: {x}, y: {y}, z: {z}',
            dimension=dimension,
            category=category,
            tags=json.dumps(tags, ensure_ascii=False),
            images='[]',
            authorId=authorId or authorName,
            authorName=authorName,
            createdAt=now,
            updatedAt=now,
            confirmed=False
        )
        self.archives[archive.id] = archive
        self._save()
        return archive

    def get_archive(self, archive_id: str) -> Optional[Archive]:
        return self.archives.get(archive_id)

    def get_all_archives(self) -> List[Archive]:
        return list(self.archives.values())

    def update_archive(self, archive_id: str, **kwargs) -> Optional[Archive]:
        archive = self.archives.get(archive_id)
        if archive:
            for key, value in kwargs.items():
                if hasattr(archive, key):
                    setattr(archive, key, value)
            archive.updatedAt = datetime.now().isoformat()
            self._save()
        return archive

    def delete_archive(self, archive_id: str) -> bool:
        if archive_id in self.archives:
            del self.archives[archive_id]
            self._save()
            return True
        return False

    def search_archives(
        self,
        keyword: str = None,
        category: str = None,
        tags: List[str] = None
    ) -> List[Archive]:
        results = self.get_all_archives()
        if keyword:
            keyword = keyword.lower()
            results = [
                a for a in results
                if keyword in a.title.lower()
                or keyword in a.description.lower()
            ]
        if category:
            results = [a for a in results if a.category == category]
        if tags and tags:
            results = [
                a for a in results
                if any(tag in json.loads(a.tags) for tag in tags)
            ]
        return results


storage: Optional[ArchiveStorage] = None
plugin_data_dir: Optional[str] = None
images_dir: Optional[str] = None


def get_dimension(world: str) -> str:
    if world == 'minecraft:the_nether':
        return 'NETHER'
    elif world == 'minecraft:the_end':
        return 'END'
    return 'OVERWORLD'


def format_dimension(dim: str) -> str:
    dim_map = {
        'OVERWORLD': '主世界',
        'NETHER': '地狱',
        'END': '末地'
    }
    return dim_map.get(dim, dim)


def on_load(server, prev):
    global storage, plugin_data_dir, images_dir

    plugin_data_dir = os.path.join(server.get_data_folder(), 'archive_sync')
    images_dir = os.path.join(plugin_data_dir, 'images')
    os.makedirs(images_dir, exist_ok=True)

    storage = ArchiveStorage(plugin_data_dir)

    # 启动 API 服务器
    start_api_server(host='0.0.0.0', port=8000)

    from mcdreforged.api.command import Literal, Text, Integer, GreedyText, QuotableText

    root = Literal('!!archive')

    root.then(
        Literal('create')
        .then(QuotableText('title'))
        .then(QuotableText('desc'))
        .runs(lambda src, ctx: create_archive(server, src, ctx['title'], ctx['desc']))
    )
    root.then(Literal('list').runs(lambda src: list_archives(server, src)))
    root.then(Literal('info').then(Text('id')).runs(lambda src, ctx: show_archive(server, src, ctx['id'])))
    root.then(Literal('confirm').then(Text('id')).runs(lambda src, ctx: confirm_archive(server, src, ctx['id'])))
    root.then(Literal('delete').then(Text('id')).runs(lambda src, ctx: delete_archive(server, src, ctx['id'])))
    root.then(Literal('search').then(GreedyText('keyword')).runs(lambda src, ctx: search_archives(server, src, ctx['keyword'])))
    root.then(Literal('help').runs(lambda src: show_help(server, src)))

    server.register_command(root)
    server.register_help_message('!!archive', '建筑与机器档案管理')
    server.logger.info('✅ Archive Sync 已加载！API 运行在 http://localhost:8000')


def create_archive(server, src, title: str, desc: str):
    if not src.is_player:
        src.reply('§c只有玩家可以创建档案！')
        return

    player = src.player
    info = src.get_info()

    try:
        x, y, z = int(info.x), int(info.y), int(info.z)
        dimension = get_dimension(info.world)
    except Exception:
        src.reply('§c无法获取坐标信息！')
        return

    archive = storage.create_archive(
        title=title,
        description=desc,
        x=x,
        y=y,
        z=z,
        dimension=dimension,
        category='OTHERS',
        tags=[],
        authorName=player
    )

    src.reply(f'§a✅ 档案已创建！')
    src.reply(f'§e标题: {archive.title}')
    src.reply(f'§e坐标: {archive.coordinates} ({format_dimension(archive.dimension)})')
    src.reply(f'§7ID: {archive.id}')
    src.reply('')
    src.reply('§b💡 接下来:')
    src.reply('§71. 在网站上上传截图、编辑分类和标签')
    src.reply(f'§72. !!archive confirm {archive.id[:8]} 确认档案')


def list_archives(server, src):
    archives = storage.get_all_archives()
    if not archives:
        src.reply('§e暂无档案')
        return

    src.reply('§b=== 档案列表 ===')
    for a in archives:
        status = '§a✓' if a.confirmed else '§7○'
        category_map = {'BUILDING': '建筑', 'MACHINE': '机器', 'FARM': '农场', 'OTHERS': '其他'}
        cat = category_map.get(a.category, a.category)
        src.reply(f'{status} §f{a.id[:8]}... {a.title} - {cat} - {a.authorName}')


def show_archive(server, src, archive_id: str):
    archive = storage.get_archive(archive_id)
    if not archive:
        src.reply('§c档案不存在！')
        return

    category_map = {'BUILDING': '建筑', 'MACHINE': '机器', 'FARM': '农场', 'OTHERS': '其他'}

    src.reply('§b=== 档案详情 ===')
    src.reply(f'§fID: {archive.id}')
    src.reply(f'§f标题: {archive.title}')
    src.reply(f'§f坐标: {archive.coordinates}')
    src.reply(f'§f维度: {format_dimension(archive.dimension)}')
    src.reply(f'§f分类: {category_map.get(archive.category, archive.category)}')
    src.reply(f'§f创建者: {archive.authorName}')
    src.reply(f'§f状态: {"§a已确认" if archive.confirmed else "§7未确认"}')
    if archive.description:
        src.reply(f'§f描述: {archive.description}')


def confirm_archive(server, src, archive_id: str):
    archive = storage.get_archive(archive_id)
    if not archive:
        src.reply('§c档案不存在！')
        return

    if src.is_player and archive.authorName != src.player:
        src.reply('§c你只能确认自己创建的档案！')
        return

    storage.update_archive(archive_id, confirmed=True)
    src.reply('§a✅ 档案已确认！')


def delete_archive(server, src, archive_id: str):
    archive = storage.get_archive(archive_id)
    if not archive:
        src.reply('§c档案不存在！')
        return

    if src.is_player and archive.authorName != src.player:
        src.reply('§c你只能删除自己创建的档案！')
        return

    storage.delete_archive(archive_id)
    src.reply('§a✅ 档案已删除！')


def search_archives(server, src, keyword: str):
    results = storage.search_archives(keyword=keyword)
    if not results:
        src.reply('§e未找到匹配的档案')
        return

    src.reply(f'§b=== 搜索结果 ({len(results)}) ===')
    for a in results:
        status = '§a✓' if a.confirmed else '§7○'
        src.reply(f'{status} §f{a.id[:8]}... {a.title}')


def show_help(server, src):
    src.reply('§b=== 档案管理帮助 ===')
    src.reply('§f!!archive create "<标题>" "<描述>" - 在当前位置创建档案')
    src.reply('§f!!archive list - 列出所有档案')
    src.reply('§f!!archive info <id> - 查看档案详情')
    src.reply('§f!!archive confirm <id> - 确认档案')
    src.reply('§f!!archive delete <id> - 删除档案')
    src.reply('§f!!archive search <关键词> - 搜索档案')
    src.reply('§f!!archive help - 显示帮助')


# ======================================
# API 服务器部分
# ======================================

class APIHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        try:
            if self.path == '/api/archives':
                self.send_archives()
            elif self.path == '/api/archives/confirmed':
                self.send_archives(confirmed_only=True)
            elif self.path.startswith('/api/archives/'):
                self.send_single_archive()
            elif self.path.startswith('/api/images/'):
                self.send_image()
            else:
                self.send_error(404, 'Not Found')
        except Exception as e:
            self.send_json({'error': str(e)}, 500)

    def do_POST(self):
        try:
            if self.path.startswith('/api/archives/') and self.path.endswith('/images'):
                self.upload_image()
            else:
                self.send_error(404, 'Not Found')
        except Exception as e:
            self.send_json({'error': str(e)}, 500)

    def do_PUT(self):
        try:
            if self.path.startswith('/api/archives/'):
                self.update_archive()
            else:
                self.send_error(404, 'Not Found')
        except Exception as e:
            self.send_json({'error': str(e)}, 500)

    def do_DELETE(self):
        try:
            if self.path.startswith('/api/archives/'):
                self.delete_archive()
            else:
                self.send_error(404, 'Not Found')
        except Exception as e:
            self.send_json({'error': str(e)}, 500)

    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def send_archives(self, confirmed_only=False):
        archives = storage.get_all_archives()
        if confirmed_only:
            archives = [a for a in archives if a.confirmed]

        result = []
        for a in archives:
            images = json.loads(a.images)
            result.append({
                'id': a.id,
                'title': a.title,
                'description': a.description,
                'coordinates': a.coordinates,
                'dimension': a.dimension,
                'category': a.category,
                'tags': json.loads(a.tags),
                'images': [{'filename': f, 'url': f'/api/images/{f}'} for f in images],
                'authorId': a.authorId,
                'authorName': a.authorName,
                'createdAt': a.createdAt,
                'updatedAt': a.updatedAt,
                'confirmed': a.confirmed
            })

        self.send_json({'archives': result})

    def send_single_archive(self):
        archive_id = self.path.split('/')[-1]
        archive = storage.get_archive(archive_id)

        if not archive:
            self.send_json({'error': 'Archive not found'}, 404)
            return

        images = json.loads(archive.images)
        result = {
            'id': archive.id,
            'title': archive.title,
            'description': archive.description,
            'coordinates': archive.coordinates,
            'dimension': archive.dimension,
            'category': archive.category,
            'tags': json.loads(archive.tags),
            'images': [{'filename': f, 'url': f'/api/images/{f}'} for f in images],
            'authorId': archive.authorId,
            'authorName': archive.authorName,
            'createdAt': archive.createdAt,
            'updatedAt': archive.updatedAt,
            'confirmed': archive.confirmed
        }

        self.send_json({'archive': result})

    def update_archive(self):
        archive_id = self.path.split('/')[-1]
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body.decode('utf-8'))

        kwargs = {}
        if 'title' in data:
            kwargs['title'] = data['title']
        if 'description' in data:
            kwargs['description'] = data['description']
        if 'category' in data:
            kwargs['category'] = data['category']
        if 'tags' in data:
            kwargs['tags'] = json.dumps(data['tags'])
        if 'confirmed' in data:
            kwargs['confirmed'] = data['confirmed']

        archive = storage.update_archive(archive_id, **kwargs)

        if not archive:
            self.send_json({'error': 'Archive not found'}, 404)
            return

        images = json.loads(archive.images)
        result = {
            'id': archive.id,
            'title': archive.title,
            'description': archive.description,
            'coordinates': archive.coordinates,
            'dimension': archive.dimension,
            'category': archive.category,
            'tags': json.loads(archive.tags),
            'images': [{'filename': f, 'url': f'/api/images/{f}'} for f in images],
            'authorId': archive.authorId,
            'authorName': archive.authorName,
            'createdAt': archive.createdAt,
            'updatedAt': archive.updatedAt,
            'confirmed': archive.confirmed
        }

        self.send_json({'archive': result})

    def delete_archive(self):
        archive_id = self.path.split('/')[-1]
        success = storage.delete_archive(archive_id)

        if success:
            self.send_json({'success': True})
        else:
            self.send_json({'error': 'Archive not found'}, 404)

    def upload_image(self):
        # 解析路径: /api/archives/{id}/images
        parts = self.path.split('/')
        if len(parts) < 4:
            self.send_json({'error': 'Invalid path'}, 400)
            return

        archive_id = parts[-2]
        archive = storage.get_archive(archive_id)

        if not archive:
            self.send_json({'error': 'Archive not found'}, 404)
            return

        content_length = int(self.headers.get('Content-Length', 0))
        content_type = self.headers.get('Content-Type', '')

        # 读取图片数据
        image_data = self.rfile.read(content_length)

        # 生成文件名
        filename = f'{archive_id}_{int(time.time())}.png'
        filepath = os.path.join(images_dir, filename)

        # 保存图片
        with open(filepath, 'wb') as f:
            f.write(image_data)

        # 更新档案
        images = json.loads(archive.images)
        images.append(filename)
        storage.update_archive(archive_id, images=json.dumps(images))

        self.send_json({
            'success': True,
            'filename': filename,
            'url': f'/api/images/{filename}'
        })

    def send_image(self):
        filename = self.path.split('/')[-1]
        filepath = os.path.join(images_dir, filename)

        if not os.path.exists(filepath):
            self.send_json({'error': 'Image not found'}, 404)
            return

        self.send_response(200)
        self.send_header('Content-Type', 'image/png')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

        with open(filepath, 'rb') as f:
            self.wfile.write(f.read())


_server_thread: Optional[threading.Thread] = None
_http_server: Optional[HTTPServer] = None


def start_api_server(host: str = '0.0.0.0', port: int = 8000):
    global _http_server, _server_thread
    _http_server = HTTPServer((host, port), APIHandler)

    def run():
        print(f'🌐 Archive Sync API running on http://{host}:{port}')
        _http_server.serve_forever()

    _server_thread = threading.Thread(target=run, daemon=True)
    _server_thread.start()
