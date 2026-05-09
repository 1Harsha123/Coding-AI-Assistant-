from django.contrib import admin
from .models import ChatMessage
from django.utils.html import format_html
from django.utils import timezone
from datetime import timedelta


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    """
    Modern, clean admin interface for ChatMessage
    """
    
    # ========== LIST VIEW ==========
    list_display = (
        'smart_icon',
        'short_message',
        'role_badge',
        'type_badge',
        'session_short',
        'time_ago',
    )
    
    list_display_links = ('short_message',)
    
    # ========== SEARCH & FILTER ==========
    search_fields = ('message', 'session_id')
    list_filter = (
        'role',
        'type',
        'level',
        ('created_at', admin.DateFieldListFilter),
    )
    
    # ========== ORGANIZATION ==========
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    list_per_page = 20
    
    # ========== READONLY ==========
    readonly_fields = ('created_at', 'formatted_message')
    
    # ========== FIELD SETS ==========
    fieldsets = (
        ('Conversation Info', {
            'fields': ('session_id', 'role', 'type', 'level'),
            'classes': ('wide',),
        }),
        ('Message', {
            'fields': ('formatted_message',),
            'classes': ('wide',),
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',),
        }),
    )
    
    # ========== CUSTOM METHODS ==========
    
    def smart_icon(self, obj):
        """Display smart icon based on role and type"""
        icons = {
            ('user', 'error_explain'): '🐛',
            ('user', 'code_review'): '👨‍💻',
            ('user', 'explain_concept'): '📚',
            ('user', 'general'): '💬',
            ('assistant', 'error_explain'): '🔧',
            ('assistant', 'code_review'): '✨',
            ('assistant', 'explain_concept'): '🎓',
            ('assistant', 'general'): '🤖',
        }
        default_user = '👤' if obj.role == 'user' else '🤖'
        return icons.get((obj.role, obj.type), default_user)
    smart_icon.short_description = ''
    smart_icon.admin_order_field = 'role'
    
    def short_message(self, obj):
        """Clean message preview"""
        msg = obj.message[:60]
        if len(obj.message) > 60:
            msg += '...'
        return msg
    short_message.short_description = 'Message'
    
    def role_badge(self, obj):
        """Modern role badge"""
        colors = {
            'user': ('#10B981', '👤 User'),
            'assistant': ('#3B82F6', '🤖 Assistant'),
        }
        color, text = colors.get(obj.role, ('#6B7280', obj.role))
        return format_html(
            '<span style="background: {}; color: white; padding: 2px 10px; '
            'border-radius: 20px; font-size: 11px; font-weight: 500;">{}</span>',
            color, text
        )
    role_badge.short_description = 'Role'
    
    def type_badge(self, obj):
        """Clean type badge"""
        badges = {
            'error_explain': '🐛 Error',
            'code_review': '👨‍💻 Review',
            'explain_concept': '📚 Concept',
            'general': '💬 Chat',
        }
        text = badges.get(obj.type, obj.type)
        return format_html(
            '<span style="background: #F3F4F6; color: #374151; padding: 2px 8px; '
            'border-radius: 12px; font-size: 11px;">{}</span>',
            text
        )
    type_badge.short_description = 'Type'
    
    def session_short(self, obj):
        """Short session ID"""
        short_id = obj.session_id[:12]
        if len(obj.session_id) > 12:
            short_id += '...'
        return format_html(
            '<code style="font-size: 11px; background: #F3F4F6; padding: 2px 6px; '
            'border-radius: 6px;">{}</code>',
            short_id
        )
    session_short.short_description = 'Session'
    
    def time_ago(self, obj):
        """Human readable time"""
        now = timezone.now()
        diff = now - obj.created_at
        
        if diff.days == 0:
            if diff.seconds < 60:
                return f'{diff.seconds}s ago'
            elif diff.seconds < 3600:
                minutes = diff.seconds // 60
                return f'{minutes}m ago'
            else:
                hours = diff.seconds // 3600
                return f'{hours}h ago'
        elif diff.days == 1:
            return 'Yesterday'
        elif diff.days < 7:
            return f'{diff.days}d ago'
        else:
            return obj.created_at.strftime('%b %d')
    time_ago.short_description = 'Time'
    
    def formatted_message(self, obj):
        """Display message nicely formatted"""
        import json
        
        # Try to parse as JSON (assistant responses)
        try:
            data = json.loads(obj.message)
            if isinstance(data, dict):
                html = '<div style="background: #F9FAFB; padding: 15px; border-radius: 8px;">'
                
                if 'message' in data:
                    html += f'<div style="margin-bottom: 10px;"><strong>💬 Response</strong><br>{data["message"]}</div>'
                
                if 'code' in data and data['code']:
                    html += f'<div style="margin-top: 10px;"><strong>💻 Code</strong>'
                    html += f'<pre style="background: #1F2937; color: #E5E7EB; padding: 10px; border-radius: 6px; overflow-x: auto; font-size: 12px;">{data["code"]}</pre></div>'
                
                if 'tip' in data and data['tip']:
                    html += f'<div style="margin-top: 10px; padding: 8px; background: #FEF3C7; border-radius: 6px;">'
                    html += f'<strong>💡 Tip</strong><br>{data["tip"]}</div>'
                
                html += '</div>'
                return format_html(html)
        except:
            pass
        
        # Plain text message
        return format_html(
            '<div style="background: #F9FAFB; padding: 12px; border-radius: 8px; '
            'white-space: pre-wrap; font-family: monospace; font-size: 13px;">{}</div>',
            obj.message
        )
    formatted_message.short_description = 'Message Content'
    
    # ========== BULK ACTIONS ==========
    actions = ['export_selected']
    
    def export_selected(self, request, queryset):
        """Export selected messages as JSON"""
        import json
        from django.http import HttpResponse
        
        data = []
        for msg in queryset:
            data.append({
                'session': msg.session_id,
                'role': msg.role,
                'type': msg.type,
                'level': msg.level,
                'message': msg.message,
                'time': msg.created_at.isoformat(),
            })
        
        response = HttpResponse(
            json.dumps(data, indent=2),
            content_type='application/json'
        )
        response['Content-Disposition'] = 'attachment; filename="chat_export.json"'
        return response
    export_selected.short_description = '📥 Export selected as JSON'


# ========== SIMPLE DASHBOARD STATS ==========
from django.contrib.admin import AdminSite
from django.db.models import Count


class ModernAdminSite(AdminSite):
    """Clean admin site with simple stats"""
    site_header = '🤖 CodeBuddy'
    site_title = 'CodeBuddy Admin'
    index_title = 'Dashboard'
    
    def index(self, request, extra_context=None):
        # Simple stats
        from django.utils import timezone
        today = timezone.now().date()
        
        extra_context = extra_context or {}
        extra_context.update({
            'total_messages': ChatMessage.objects.count(),
            'today_messages': ChatMessage.objects.filter(created_at__date=today).count(),
            'total_sessions': ChatMessage.objects.values('session_id').distinct().count(),
            'user_count': ChatMessage.objects.filter(role='user').count(),
            'assistant_count': ChatMessage.objects.filter(role='assistant').count(),
        })
        return super().index(request, extra_context=extra_context)


# Use custom admin site (optional - comment out to use default)
# admin_site = ModernAdminSite(name='codebuddy')
# admin_site.register(ChatMessage, ChatMessageAdmin)