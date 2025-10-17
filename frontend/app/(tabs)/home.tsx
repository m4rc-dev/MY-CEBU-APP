import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  FlatList,
  TouchableOpacity,
  StyleSheet,
  RefreshControl,
  Image,
  ActivityIndicator,
} from 'react-native';
import { useAuth } from '../../contexts/AuthContext';
import { useRouter } from 'expo-router';
import axios from 'axios';
import { Ionicons } from '@expo/vector-icons';
import { Picker } from '@react-native-picker/picker';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

const CEBU_BARANGAYS = [
  'All Barangays', 'Apas', 'Guadalupe', 'Lahug', 'Mabolo', 'Talamban',
  'Busay', 'Capitol Site', 'Kasambagan', 'Sambag I', 'Sambag II',
  'Pardo', 'Tisa', 'Basak San Nicolas', 'Basak Pardo', 'Pahina Central'
];

const CATEGORIES = ['All Categories', 'Infrastructure', 'Safety', 'Cleanliness', 'Utilities', 'Others'];
const STATUS_OPTIONS = ['All Status', 'pending', 'in_progress', 'resolved'];

interface Post {
  id: string;
  title: string;
  description: string;
  barangay: string;
  category: string;
  images: string[];
  author_username: string;
  upvote_count: number;
  comment_count: number;
  status: string;
  created_at: string;
}

export default function HomeScreen() {
  const { token, user } = useAuth();
  const router = useRouter();
  const [posts, setPosts] = useState<Post[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [barangayFilter, setBarangayFilter] = useState('All Barangays');
  const [categoryFilter, setCategoryFilter] = useState('All Categories');
  const [statusFilter, setStatusFilter] = useState('All Status');

  const fetchPosts = async () => {
    try {
      const params: any = {};
      if (barangayFilter !== 'All Barangays') params.barangay = barangayFilter;
      if (categoryFilter !== 'All Categories') params.category = categoryFilter;
      if (statusFilter !== 'All Status') params.status_filter = statusFilter;

      const response = await axios.get(`${BACKEND_URL}/api/posts`, { params });
      setPosts(response.data);
    } catch (error) {
      console.error('Error fetching posts:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchPosts();
  }, [barangayFilter, categoryFilter, statusFilter]);

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    fetchPosts();
  }, [barangayFilter, categoryFilter, statusFilter]);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'pending': return '#E67E22';
      case 'in_progress': return '#3498DB';
      case 'resolved': return '#27AE60';
      default: return '#95A5A6';
    }
  };

  const renderPost = ({ item }: { item: Post }) => (
    <TouchableOpacity
      style={styles.postCard}
      onPress={() => router.push(`/post/${item.id}`)}
    >
      {item.images && item.images.length > 0 && (
        <Image
          source={{ uri: item.images[0] }}
          style={styles.postImage}
          resizeMode="cover"
        />
      )}
      
      <View style={styles.postContent}>
        <View style={styles.postHeader}>
          <Text style={styles.postTitle} numberOfLines={2}>{item.title}</Text>
          <View style={[styles.statusBadge, { backgroundColor: getStatusColor(item.status) }]}>
            <Text style={styles.statusText}>{item.status}</Text>
          </View>
        </View>
        
        <Text style={styles.postDescription} numberOfLines={2}>
          {item.description}
        </Text>
        
        <View style={styles.postMeta}>
          <View style={styles.metaItem}>
            <Ionicons name="location" size={14} color="#7F8C8D" />
            <Text style={styles.metaText}>{item.barangay}</Text>
          </View>
          <View style={styles.metaItem}>
            <Ionicons name="pricetag" size={14} color="#7F8C8D" />
            <Text style={styles.metaText}>{item.category}</Text>
          </View>
        </View>
        
        <View style={styles.postFooter}>
          <View style={styles.metaItem}>
            <Ionicons name="person" size={14} color="#95A5A6" />
            <Text style={styles.metaText}>{item.author_username}</Text>
          </View>
          <View style={styles.statsContainer}>
            <View style={styles.metaItem}>
              <Ionicons name="arrow-up" size={14} color="#E74C3C" />
              <Text style={styles.metaText}>{item.upvote_count}</Text>
            </View>
            <View style={styles.metaItem}>
              <Ionicons name="chatbubble" size={14} color="#3498DB" />
              <Text style={styles.metaText}>{item.comment_count}</Text>
            </View>
          </View>
        </View>
      </View>
    </TouchableOpacity>
  );

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#E74C3C" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.filtersContainer}>
        <View style={styles.filterRow}>
          <View style={styles.filterItem}>
            <Picker
              selectedValue={barangayFilter}
              onValueChange={setBarangayFilter}
              style={styles.picker}
            >
              {CEBU_BARANGAYS.map(brgy => (
                <Picker.Item key={brgy} label={brgy} value={brgy} />
              ))}
            </Picker>
          </View>
        </View>
        
        <View style={styles.filterRow}>
          <View style={styles.filterItem}>
            <Picker
              selectedValue={categoryFilter}
              onValueChange={setCategoryFilter}
              style={styles.picker}
            >
              {CATEGORIES.map(cat => (
                <Picker.Item key={cat} label={cat} value={cat} />
              ))}
            </Picker>
          </View>
          
          <View style={styles.filterItem}>
            <Picker
              selectedValue={statusFilter}
              onValueChange={setStatusFilter}
              style={styles.picker}
            >
              {STATUS_OPTIONS.map(status => (
                <Picker.Item key={status} label={status} value={status} />
              ))}
            </Picker>
          </View>
        </View>
      </View>

      <FlatList
        data={posts}
        renderItem={renderPost}
        keyExtractor={item => item.id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={['#E74C3C']} />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="document-text-outline" size={64} color="#BDC3C7" />
            <Text style={styles.emptyText}>No posts found</Text>
          </View>
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#ECF0F1',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#ECF0F1',
  },
  filtersContainer: {
    backgroundColor: '#FFF',
    padding: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#BDC3C7',
  },
  filterRow: {
    flexDirection: 'row',
    gap: 8,
  },
  filterItem: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#BDC3C7',
    borderRadius: 8,
    marginBottom: 8,
  },
  picker: {
    height: 40,
  },
  listContent: {
    padding: 16,
  },
  postCard: {
    backgroundColor: '#FFF',
    borderRadius: 12,
    marginBottom: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
    overflow: 'hidden',
  },
  postImage: {
    width: '100%',
    height: 200,
    backgroundColor: '#ECF0F1',
  },
  postContent: {
    padding: 16,
  },
  postHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 8,
  },
  postTitle: {
    flex: 1,
    fontSize: 18,
    fontWeight: 'bold',
    color: '#2C3E50',
    marginRight: 8,
  },
  statusBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 12,
  },
  statusText: {
    color: '#FFF',
    fontSize: 10,
    fontWeight: 'bold',
    textTransform: 'uppercase',
  },
  postDescription: {
    fontSize: 14,
    color: '#7F8C8D',
    marginBottom: 12,
    lineHeight: 20,
  },
  postMeta: {
    flexDirection: 'row',
    gap: 16,
    marginBottom: 12,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#ECF0F1',
  },
  metaItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  metaText: {
    fontSize: 12,
    color: '#95A5A6',
  },
  postFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  statsContainer: {
    flexDirection: 'row',
    gap: 16,
  },
  emptyContainer: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 48,
  },
  emptyText: {
    marginTop: 16,
    fontSize: 16,
    color: '#95A5A6',
  },
});