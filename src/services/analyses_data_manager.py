#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ARQV30 Enhanced v3.0 - Analyses Data Manager ULTRA ROBUSTO
Gerenciador central que garante uso de TODOS os módulos e dados REAIS
"""

import os
import logging
import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

class AnalysesDataManager:
    """Gerenciador central ULTRA ROBUSTO de dados de análises"""

    def __init__(self):
        """Inicializa o gerenciador com validação completa"""
        self.base_path = Path("analyses_data")

        # TODOS os módulos OBRIGATÓRIOS da pasta analyses_data
        self.required_modules = {
            'analyses': {'priority': 1, 'required': True, 'description': 'Análises principais'},
            'avatars': {'priority': 2, 'required': True, 'description': 'Avatars ultra-detalhados'},
            'drivers_mentais': {'priority': 3, 'required': True, 'description': 'Drivers psicológicos'},
            'concorrencia': {'priority': 4, 'required': True, 'description': 'Análise competitiva'},
            'funil_vendas': {'priority': 5, 'required': True, 'description': 'Otimização de funil'},
            'insights': {'priority': 6, 'required': True, 'description': 'Insights estratégicos'},
            'metricas': {'priority': 7, 'required': True, 'description': 'Métricas e KPIs'},
            'palavras_chave': {'priority': 8, 'required': True, 'description': 'Keywords estratégicas'},
            'pesquisa_web': {'priority': 9, 'required': True, 'description': 'Dados web reais'},
            'plano_acao': {'priority': 10, 'required': True, 'description': 'Planos acionáveis'},
            'posicionamento': {'priority': 11, 'required': True, 'description': 'Posicionamento estratégico'},
            'predicoes_futuro': {'priority': 12, 'required': True, 'description': 'Predições baseadas em dados'},
            'provas_visuais': {'priority': 13, 'required': True, 'description': 'Evidências visuais'},
            'anti_objecao': {'priority': 14, 'required': True, 'description': 'Sistema anti-objeção'},
            'pre_pitch': {'priority': 15, 'required': True, 'description': 'Pré-pitch estratégico'},
            'reports': {'priority': 16, 'required': True, 'description': 'Relatórios finais'},
            'users': {'priority': 17, 'required': False, 'description': 'Dados de usuários'},
            'files': {'priority': 18, 'required': False, 'description': 'Arquivos auxiliares'},
            'logs': {'priority': 19, 'required': False, 'description': 'Logs do sistema'},
            'metadata': {'priority': 20, 'required': False, 'description': 'Metadados'},
            'progress': {'priority': 21, 'required': False, 'description': 'Progresso das análises'}
        }

        # Mapeia caminhos
        self.categories = {}
        for module_name in self.required_modules.keys():
            self.categories[module_name] = self.base_path / module_name

        # Cria TODAS as pastas necessárias
        self._ensure_all_directories()

        # Valida integridade
        self._validate_system_integrity()

        logger.info(f"📊 Analyses Data Manager ULTRA ROBUSTO inicializado com {len(self.required_modules)} módulos")

    def _ensure_all_directories(self):
        """Garante que TODAS as pastas necessárias existam"""
        for module_name, category_path in self.categories.items():
            category_path.mkdir(parents=True, exist_ok=True)

            # Cria arquivo de índice se não existir
            index_file = category_path / "index.json"
            if not index_file.exists():
                index_data = {
                    "module": module_name,
                    "description": self.required_modules[module_name]['description'],
                    "created_at": datetime.now().isoformat(),
                    "sessions": [],
                    "total_analyses": 0
                }

                with open(index_file, 'w', encoding='utf-8') as f:
                    json.dump(index_data, f, ensure_ascii=False, indent=2)

    def _validate_system_integrity(self):
        """Valida integridade completa do sistema"""
        missing_modules = []

        for module_name, module_info in self.required_modules.items():
            if module_info['required']:
                module_path = self.categories[module_name]
                if not module_path.exists():
                    missing_modules.append(module_name)

        if missing_modules:
            logger.error(f"❌ Módulos obrigatórios ausentes: {missing_modules}")
            raise Exception(f"Sistema incompleto - Módulos ausentes: {missing_modules}")

        logger.info("✅ Integridade do sistema validada - Todos os módulos disponíveis")

    def save_analysis_data(self, category: str, session_id: str, data: Any, filename: str = None, metadata: Dict = None) -> str:
        """Salva dados de análise com validação ULTRA ROBUSTA"""

        if category not in self.categories:
            raise ValueError(f"Categoria '{category}' não reconhecida. Disponíveis: {list(self.categories.keys())}")

        category_path = self.categories[category]

        # Cria pasta da sessão
        session_path = category_path / session_id
        session_path.mkdir(exist_ok=True)

        # Define nome do arquivo
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"{category}_{timestamp}.json"

        file_path = session_path / filename

        # VALIDAÇÃO CRÍTICA: Garante que dados são REAIS
        if self._validate_real_data(data, category):
            # Prepara dados para salvamento
            save_data = {
                "category": category,
                "session_id": session_id,
                "filename": filename,
                "timestamp": time.time(),
                "timestamp_iso": datetime.now().isoformat(),
                "data_validation": {
                    "is_real_data": True,
                    "has_fallback": False,
                    "quality_score": self._calculate_data_quality(data, category)
                },
                "metadata": metadata or {},
                "data": data
            }

            # Salva dados
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2, default=str)

            # Atualiza índice
            self._update_category_index(category, session_id, filename)

            logger.info(f"💾 Dados REAIS salvos: {file_path}")
            return str(file_path)
        else:
            logger.error(f"❌ Dados rejeitados - não atendem critérios de dados REAIS: {category}")
            raise ValueError(f"Dados não atendem critérios de qualidade para {category}")

    def _validate_real_data(self, data: Any, category: str) -> bool:
        """Valida se dados são REAIS (não simulados/fictícios)"""

        if not data:
            return False

        # Converte para string para análise
        data_str = str(data).lower()

        # Palavras que indicam dados fictícios/simulados
        forbidden_terms = [
            'fictício', 'simulado', 'exemplo', 'placeholder', 'mock', 'fake',
            'lorem ipsum', 'teste', 'sample', 'demo', 'hipotético',
            'imaginário', 'inventado', 'artificial', 'genérico'
        ]

        # Verifica se contém termos proibidos
        for term in forbidden_terms:
            if term in data_str:
                return False

        # Validações específicas por categoria
        if category == 'pesquisa_web':
            # Deve ter URLs reais e conteúdo extraído
            if isinstance(data, dict):
                return bool(data.get('total_resultados', 0) > 0 and data.get('extracted_content'))

        elif category == 'avatars':
            # Deve ter dados demográficos específicos
            if isinstance(data, dict):
                return bool(data.get('perfil_demografico') and data.get('dores_principais'))

        elif category == 'metricas':
            # Deve ter números e métricas reais
            return any(char.isdigit() for char in data_str)

        return True

    def _calculate_data_quality(self, data: Any, category: str) -> float:
        """Calcula pontuação de qualidade dos dados (0-100)"""

        base_score = 60.0  # Pontuação base

        if not data:
            return 0.0

        data_str = str(data)

        # Pontuação por tamanho do conteúdo
        length_score = min(len(data_str) / 1000 * 20, 20)  # Máximo 20 pontos

        # Pontuação por estrutura
        structure_score = 0
        if isinstance(data, dict):
            structure_score += 10
            if len(data.keys()) > 5:
                structure_score += 5
        elif isinstance(data, list):
            structure_score += 5
            if len(data) > 3:
                structure_score += 5

        # Pontuação por presença de números/dados
        numbers_count = sum(1 for char in data_str if char.isdigit())
        numbers_score = min(numbers_count / 50 * 10, 10)  # Máximo 10 pontos

        # Pontuação específica por categoria
        category_score = 0
        if category == 'pesquisa_web' and isinstance(data, dict):
            if data.get('total_resultados', 0) > 10:
                category_score += 5
            if data.get('extracted_content'):
                category_score += 5

        total_score = base_score + length_score + structure_score + numbers_score + category_score
        return min(total_score, 100.0)

    def _update_category_index(self, category: str, session_id: str, filename: str):
        """Atualiza índice da categoria"""

        index_file = self.categories[category] / "index.json"

        try:
            with open(index_file, 'r', encoding='utf-8') as f:
                index_data = json.load(f)
        except:
            index_data = {
                "module": category,
                "description": self.required_modules[category]['description'],
                "created_at": datetime.now().isoformat(),
                "sessions": [],
                "total_analyses": 0
            }

        # Atualiza sessões
        if session_id not in index_data["sessions"]:
            index_data["sessions"].append(session_id)

        index_data["total_analyses"] += 1
        index_data["last_updated"] = datetime.now().isoformat()

        # Salva índice atualizado
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)

    def load_analysis_data(self, category: str, session_id: str, filename: str = None) -> Optional[Any]:
        """Carrega dados de análise com validação"""

        if category not in self.categories:
            logger.error(f"Categoria não reconhecida: {category}")
            return None

        category_path = self.categories[category]
        session_path = category_path / session_id

        if not session_path.exists():
            logger.warning(f"Sessão não encontrada: {session_id} em {category}")
            return None

        if filename:
            file_path = session_path / filename
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                return loaded_data.get('data', loaded_data)  # Retorna dados ou estrutura completa
        else:
            # Retorna arquivo mais recente
            files = list(session_path.glob(f"{category}_*.json"))
            if files:
                latest_file = max(files, key=os.path.getctime)
                with open(latest_file, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                return loaded_data.get('data', loaded_data)

        return None

    def get_comprehensive_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Retorna resumo ULTRA COMPLETO de uma sessão"""

        summary = {
            'session_id': session_id,
            'analysis_timestamp': datetime.now().isoformat(),
            'system_validation': {
                'all_modules_available': True,
                'required_modules_count': len([m for m in self.required_modules.values() if m['required']]),
                'optional_modules_count': len([m for m in self.required_modules.values() if not m['required']])
            },
            'modules_analysis': {},
            'data_quality': {},
            'completeness_score': 0.0,
            'recommendations': []
        }

        total_priority_score = 0
        max_priority_score = 0

        for module_name, module_info in self.required_modules.items():
            module_path = self.categories[module_name]
            session_path = module_path / session_id

            module_analysis = {
                'priority': module_info['priority'],
                'required': module_info['required'],
                'description': module_info['description'],
                'has_data': False,
                'files_count': 0,
                'last_updated': None,
                'quality_score': 0.0
            }

            if session_path.exists():
                files = list(session_path.glob("*.json"))
                if files:
                    module_analysis['has_data'] = True
                    module_analysis['files_count'] = len(files)

                    # Calcula qualidade média dos dados
                    quality_scores = []
                    for file_path in files:
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                file_data = json.load(f)

                            data_validation = file_data.get('data_validation', {})
                            quality_score = data_validation.get('quality_score', 0)
                            quality_scores.append(quality_score)

                            # Última atualização
                            mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                            if not module_analysis['last_updated'] or mtime > module_analysis['last_updated']:
                                module_analysis['last_updated'] = mtime.isoformat()

                        except Exception as e:
                            logger.warning(f"Erro ao processar {file_path}: {e}")
                            continue

                    if quality_scores:
                        module_analysis['quality_score'] = sum(quality_scores) / len(quality_scores)

            # Calcula pontuação de completude
            if module_info['required']:
                max_priority_score += (21 - module_info['priority'])  # Prioridade invertida
                if module_analysis['has_data']:
                    total_priority_score += (21 - module_info['priority'])

            summary['modules_analysis'][module_name] = module_analysis

        # Calcula pontuação de completude geral
        if max_priority_score > 0:
            summary['completeness_score'] = (total_priority_score / max_priority_score) * 100

        # Gera recomendações
        summary['recommendations'] = self._generate_recommendations(summary['modules_analysis'])

        return summary

    def _generate_recommendations(self, modules_analysis: Dict) -> List[str]:
        """Gera recomendações baseadas na análise dos módulos"""

        recommendations = []

        # Verifica módulos obrigatórios faltantes
        missing_required = []
        low_quality = []

        for module_name, analysis in modules_analysis.items():
            if analysis['required'] and not analysis['has_data']:
                missing_required.append(module_name)
            elif analysis['has_data'] and analysis['quality_score'] < 70:
                low_quality.append(module_name)

        if missing_required:
            recommendations.append(f"CRÍTICO: Módulos obrigatórios ausentes: {', '.join(missing_required)}")

        if low_quality:
            recommendations.append(f"ATENÇÃO: Módulos com baixa qualidade (refazer): {', '.join(low_quality)}")

        # Recomendações de melhoria
        pesquisa_web = modules_analysis.get('pesquisa_web', {})
        if pesquisa_web.get('quality_score', 0) < 80:
            recommendations.append("Melhorar qualidade da pesquisa web - mais fontes e dados")

        avatars = modules_analysis.get('avatars', {})
        if not avatars.get('has_data'):
            recommendations.append("Criar avatars ultra-detalhados baseados em dados reais")

        return recommendations

    def process_and_consolidate(self, analysis_data: Dict[str, Any], session_id: str = None) -> Dict[str, Any]:
        """Processa e consolida dados de análise de forma robusta"""
        
        logger.info("🔄 Processando e consolidando dados de análise...")
        
        try:
            # Analisa todos os módulos disponíveis
            modules_analysis = self._analyze_all_modules(analysis_data)
            
            # Gera dados consolidados
            consolidated_data = {
                "session_id": session_id,
                "timestamp": datetime.now().isoformat(),
                "modules_analysis": modules_analysis,
                "data_quality_score": self._calculate_overall_quality(modules_analysis),
                "consolidation_summary": self._create_consolidation_summary(modules_analysis),
                "recommendations": self._generate_recommendations(modules_analysis),
                "processed_data": self._extract_processed_data(analysis_data),
                "status": "SUCCESS"
            }
            
            logger.info(f"✅ Consolidação concluída - Score: {consolidated_data['data_quality_score']}%")
            return consolidated_data
            
        except Exception as e:
            logger.error(f"❌ Erro na consolidação: {e}")
            return {
                "session_id": session_id,
                "timestamp": datetime.now().isoformat(),
                "status": "ERROR",
                "error": str(e),
                "fallback_data": self._create_fallback_consolidation(analysis_data)
            }

    def _extract_processed_data(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extrai dados processados de forma segura"""
        
        processed = {
            "avatar_data": {},
            "market_analysis": {},
            "psychological_analysis": {},
            "funnel_analysis": {},
            "strategic_insights": {},
            "quality_indicators": {}
        }
        
        try:
            # Extrai avatar se disponível
            if 'avatar_ultra_detalhado' in analysis_data:
                processed['avatar_data'] = analysis_data['avatar_ultra_detalhado']
            elif 'avatars' in analysis_data:
                processed['avatar_data'] = analysis_data['avatars']
            
            # Extrai análise de mercado
            if 'analise_mercado' in analysis_data:
                processed['market_analysis'] = analysis_data['analise_mercado']
            elif 'pesquisa_web_massiva' in analysis_data:
                processed['market_analysis'] = {
                    "fonte": "pesquisa_web",
                    "dados": analysis_data['pesquisa_web_massiva']
                }
            
            # Extrai análise psicológica
            if 'agentes_psicologicos_detalhados' in analysis_data:
                processed['psychological_analysis'] = analysis_data['agentes_psicologicos_detalhados']
            
            # Extrai análise de funil
            if 'analise_funil' in analysis_data:
                processed['funnel_analysis'] = analysis_data['analise_funil']
            
            # Extrai insights estratégicos
            if 'insights_estrategicos' in analysis_data:
                processed['strategic_insights'] = analysis_data['insights_estrategicos']
            
            # Indicadores de qualidade
            processed['quality_indicators'] = {
                "has_avatar": bool(processed['avatar_data']),
                "has_market_data": bool(processed['market_analysis']),
                "has_psychological": bool(processed['psychological_analysis']),
                "data_completeness": self._calculate_data_completeness(processed)
            }
            
        except Exception as e:
            logger.warning(f"⚠️ Erro ao extrair dados processados: {e}")
        
        return processed

    def _calculate_data_completeness(self, processed_data: Dict[str, Any]) -> float:
        """Calcula completude dos dados"""
        
        total_modules = 5
        available_modules = sum([
            1 if processed_data['avatar_data'] else 0,
            1 if processed_data['market_analysis'] else 0,
            1 if processed_data['psychological_analysis'] else 0,
            1 if processed_data['funnel_analysis'] else 0,
            1 if processed_data['strategic_insights'] else 0
        ])
        
        return (available_modules / total_modules) * 100

    def _create_fallback_consolidation(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Cria consolidação de fallback"""
        
        return {
            "status": "FALLBACK_APPLIED",
            "available_data": list(analysis_data.keys()) if analysis_data else [],
            "message": "Consolidação básica aplicada devido a erro",
            "recommendation": "Execute nova análise para dados completos"
        }

    def ensure_all_modules_in_final_analysis(self, session_id: str) -> Dict[str, Any]:
        """GARANTE que TODOS os módulos sejam considerados na análise final"""

        logger.info("🔍 Verificando se TODOS os módulos estão presentes na análise final...")

        final_analysis = {}
        missing_modules = []

        for module_name, module_info in self.required_modules.items():
            module_data = self.load_analysis_data(module_name, session_id)

            if module_data:
                final_analysis[module_name] = module_data
                logger.info(f"✅ Módulo {module_name} incluído na análise final")
            else:
                if module_info['required']:
                    missing_modules.append(module_name)
                    logger.warning(f"⚠️ Módulo obrigatório ausente: {module_name}")
                else:
                    logger.info(f"ℹ️ Módulo opcional ausente: {module_name}")

        # Resumo final
        final_analysis['_meta'] = {
            'total_modules': len(self.required_modules),
            'included_modules': len(final_analysis) - 1,  # -1 para excluir _meta
            'missing_required_modules': missing_modules,
            'completeness_percentage': ((len(final_analysis) - 1) / len(self.required_modules)) * 100,
            'validation_timestamp': datetime.now().isoformat(),
            'all_modules_included': len(missing_modules) == 0
        }

        if missing_modules:
            logger.error(f"❌ ANÁLISE INCOMPLETA - Módulos obrigatórios ausentes: {missing_modules}")
        else:
            logger.info("✅ ANÁLISE COMPLETA - Todos os módulos obrigatórios incluídos")

        return final_analysis

# Instância global ULTRA ROBUSTA
analyses_data_manager = AnalysesDataManager()