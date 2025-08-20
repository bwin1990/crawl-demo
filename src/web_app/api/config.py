"""
配置相关API路由
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any
from pydantic import BaseModel

from ..config import get_config

router = APIRouter(prefix="/config", tags=["config"])

class ConfigUpdateRequest(BaseModel):
    """配置更新请求"""
    config: Dict[str, Any]

@router.get("/")
async def get_all_config():
    """获取所有配置"""
    try:
        config_manager = get_config()
        return {
            "config": config_manager.get_all_config(),
            "message": "配置获取成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")

@router.get("/{key}")
async def get_config_value(key: str):
    """获取指定配置值"""
    try:
        config_manager = get_config()
        value = config_manager.get_config(key)
        if value is None:
            raise HTTPException(status_code=404, detail="配置项不存在")
        
        return {
            "key": key,
            "value": value
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")

@router.put("/{key}")
async def set_config_value(key: str, value: Any):
    """设置指定配置值"""
    try:
        config_manager = get_config()
        config_manager.set_config(key, value)
        
        return {
            "message": f"配置 {key} 设置成功",
            "key": key,
            "value": value
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设置配置失败: {str(e)}")

@router.post("/batch-update")
async def batch_update_config(request: ConfigUpdateRequest):
    """批量更新配置"""
    try:
        config_manager = get_config()
        config_manager.update_config(request.config)
        
        return {
            "message": "配置批量更新成功",
            "updated_config": request.config
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量更新配置失败: {str(e)}")

@router.post("/reset")
async def reset_config():
    """重置配置到默认值"""
    try:
        config_manager = get_config()
        config_manager.reset_config()
        
        return {
            "message": "配置重置成功",
            "config": config_manager.get_all_config()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"重置配置失败: {str(e)}")

@router.post("/validate-task")
async def validate_task_config(config: Dict[str, Any]):
    """验证任务配置"""
    try:
        config_manager = get_config()
        validated_config = config_manager.validate_task_config(config)
        
        return {
            "valid": True,
            "validated_config": validated_config,
            "message": "配置验证通过"
        }
    except Exception as e:
        return {
            "valid": False,
            "error": str(e),
            "message": "配置验证失败"
        }