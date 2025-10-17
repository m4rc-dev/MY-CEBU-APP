import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  StyleSheet,
  Image,
  TextInput,
  Alert,
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { useLocalSearchParams, useRouter, Stack } from 'expo-router';
import { useAuth } from '../../contexts/AuthContext';
import axios from 'axios';
import { Ionicons } from '@expo/vector-icons';
import { Picker } from '@react-native-picker/picker';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Post {
  id: string;
  title: string;
  description: string;
  barangay: string;
  category: string;
  images: string[];
  author_id: string;
  author_username: string;
  upvotes: string[];
  upvote_count: number;
  comment_count: number;
  status: string;
  created_at: string;
}

interface Comment {
  id: string;
  post_id: string;
  author_id: string;
  author_username: string;
  text: string;
  created_at: string;
}

export default function PostDetailScreen() {
  const { id } = useLocalSearchParams();
  const { token, user } = useAuth();
  const router = useRouter();
  const [post, setPost] = useState<Post | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const [commentText, setCommentText] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [hasUpvoted, setHasUpvoted] = useState(false);
  const [statusDialogVisible, setStatusDialogVisible] = useState(false);
  const [selectedStatus, setSelectedStatus] = useState('pending');

  useEffect(() => {
    fetchPostDetails();
    fetchComments();
  }, [id]);

  const fetchPostDetails = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/posts/${id}`);
      setPost(response.data);
      setSelectedStatus(response.data.status);
      setHasUpvoted(response.data.upvotes.includes(user?.id));
      setLoading(false);
    } catch (error) {
      console.error('Error fetching post:', error);
      Alert.alert('Error', 'Failed to load post');
      router.back();
    }
  };

  const fetchComments = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/posts/${id}/comments`);
      setComments(response.data);
    } catch (error) {
      console.error('Error fetching comments:', error);
    }
  };

  const handleUpvote = async () => {
    try {
      const response = await axios.post(
        `${BACKEND_URL}/api/posts/${id}/upvote`,
        {},
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );
      
      setHasUpvoted(response.data.upvoted);
      if (post) {
        setPost({ ...post, upvote_count: response.data.upvote_count });
      }
    } catch (error) {
      Alert.alert('Error', 'Failed to upvote');
    }
  };

  const handleComment = async () => {
    if (!commentText.trim()) {
      Alert.alert('Error', 'Please enter a comment');
      return;
    }

    setSubmitting(true);
    try {
      await axios.post(
        `${BACKEND_URL}/api/posts/${id}/comments`,
        { text: commentText },
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      setCommentText('');
      fetchComments();
      fetchPostDetails();
    } catch (error) {
      Alert.alert('Error', 'Failed to post comment');
    } finally {
      setSubmitting(false);
    }
  };

  const handleStatusUpdate = async () => {
    try {
      await axios.patch(
        `${BACKEND_URL}/api/posts/${id}/status`,
        { status: selectedStatus },
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      Alert.alert('Success', 'Status updated successfully');
      setStatusDialogVisible(false);
      fetchPostDetails();
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to update status');
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'pending': return '#E67E22';
      case 'in_progress': return '#3498DB';
      case 'resolved': return '#27AE60';
      default: return '#95A5A6';
    }
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#E74C3C" />
      </View>
    );
  }

  if (!post) {
    return null;
  }

  return (
    <>
      <Stack.Screen
        options={{
          title: 'Post Details',
          headerShown: true,
          headerStyle: { backgroundColor: '#E74C3C' },
          headerTintColor: '#FFF',
          headerTitleStyle: { fontWeight: 'bold' },
        }}
      />
      <KeyboardAvoidingView 
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.container}
        keyboardVerticalOffset={100}
      >
        <ScrollView style={styles.scrollView}>
          <View style={styles.postContainer}>
            <View style={styles.postHeader}>
              <Text style={styles.postTitle}>{post.title}</Text>
              <View style={[styles.statusBadge, { backgroundColor: getStatusColor(post.status) }]}>
                <Text style={styles.statusText}>{post.status}</Text>
              </View>
            </View>

            {user?.role === 'admin' && (
              <TouchableOpacity 
                style={styles.updateStatusButton}
                onPress={() => setStatusDialogVisible(!statusDialogVisible)}
              >
                <Ionicons name="settings" size={16} color="#3498DB" />
                <Text style={styles.updateStatusText}>Update Status</Text>
              </TouchableOpacity>
            )}

            {statusDialogVisible && user?.role === 'admin' && (
              <View style={styles.statusDialog}>
                <Picker
                  selectedValue={selectedStatus}
                  onValueChange={setSelectedStatus}
                  style={styles.statusPicker}
                >
                  <Picker.Item label="Pending" value="pending" />
                  <Picker.Item label="In Progress" value="in_progress" />
                  <Picker.Item label="Resolved" value="resolved" />
                </Picker>
                <TouchableOpacity style={styles.updateButton} onPress={handleStatusUpdate}>
                  <Text style={styles.updateButtonText}>Update</Text>
                </TouchableOpacity>
              </View>
            )}

            {post.images && post.images.length > 0 && (
              <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.imagesScroll}>
                {post.images.map((img, index) => (
                  <Image key={index} source={{ uri: img }} style={styles.postImage} />
                ))}
              </ScrollView>
            )}

            <Text style={styles.postDescription}>{post.description}</Text>

            <View style={styles.postMeta}>
              <View style={styles.metaItem}>
                <Ionicons name="location" size={16} color="#7F8C8D" />
                <Text style={styles.metaText}>{post.barangay}</Text>
              </View>
              <View style={styles.metaItem}>
                <Ionicons name="pricetag" size={16} color="#7F8C8D" />
                <Text style={styles.metaText}>{post.category}</Text>
              </View>
              <View style={styles.metaItem}>
                <Ionicons name="person" size={16} color="#7F8C8D" />
                <Text style={styles.metaText}>{post.author_username}</Text>
              </View>
            </View>

            <View style={styles.actions}>
              <TouchableOpacity 
                style={[styles.upvoteButton, hasUpvoted && styles.upvoteButtonActive]}
                onPress={handleUpvote}
              >
                <Ionicons 
                  name={hasUpvoted ? "arrow-up" : "arrow-up-outline"} 
                  size={20} 
                  color={hasUpvoted ? "#FFF" : "#E74C3C"} 
                />
                <Text style={[styles.upvoteText, hasUpvoted && styles.upvoteTextActive]}>
                  {post.upvote_count} Upvotes
                </Text>
              </TouchableOpacity>
            </View>
          </View>

          <View style={styles.commentsContainer}>
            <Text style={styles.commentsTitle}>
              Comments ({comments.length})
            </Text>

            {comments.map((comment) => (
              <View key={comment.id} style={styles.commentCard}>
                <View style={styles.commentHeader}>
                  <Ionicons name="person-circle" size={32} color="#95A5A6" />
                  <View style={styles.commentMeta}>
                    <Text style={styles.commentAuthor}>{comment.author_username}</Text>
                    <Text style={styles.commentDate}>
                      {new Date(comment.created_at).toLocaleDateString()}
                    </Text>
                  </View>
                </View>
                <Text style={styles.commentText}>{comment.text}</Text>
              </View>
            ))}
          </View>
        </ScrollView>

        <View style={styles.commentInput}>
          <TextInput
            style={styles.input}
            placeholder="Write a comment..."
            value={commentText}
            onChangeText={setCommentText}
            multiline
            placeholderTextColor="#95A5A6"
          />
          <TouchableOpacity 
            style={[styles.sendButton, submitting && styles.sendButtonDisabled]}
            onPress={handleComment}
            disabled={submitting}
          >
            {submitting ? (
              <ActivityIndicator size="small" color="#FFF" />
            ) : (
              <Ionicons name="send" size={20} color="#FFF" />
            )}
          </TouchableOpacity>
        </View>
      </KeyboardAvoidingView>
    </>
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
  scrollView: {
    flex: 1,
  },
  postContainer: {
    backgroundColor: '#FFF',
    padding: 20,
    borderBottomWidth: 1,
    borderBottomColor: '#BDC3C7',
  },
  postHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 16,
  },
  postTitle: {
    flex: 1,
    fontSize: 24,
    fontWeight: 'bold',
    color: '#2C3E50',
    marginRight: 12,
  },
  statusBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
  },
  statusText: {
    color: '#FFF',
    fontSize: 10,
    fontWeight: 'bold',
    textTransform: 'uppercase',
  },
  updateStatusButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    marginBottom: 12,
  },
  updateStatusText: {
    color: '#3498DB',
    fontSize: 14,
    fontWeight: '600',
  },
  statusDialog: {
    backgroundColor: '#F8F9FA',
    padding: 12,
    borderRadius: 8,
    marginBottom: 16,
  },
  statusPicker: {
    height: 50,
  },
  updateButton: {
    backgroundColor: '#3498DB',
    padding: 12,
    borderRadius: 8,
    alignItems: 'center',
    marginTop: 8,
  },
  updateButtonText: {
    color: '#FFF',
    fontWeight: 'bold',
  },
  imagesScroll: {
    marginBottom: 16,
  },
  postImage: {
    width: 300,
    height: 200,
    borderRadius: 12,
    marginRight: 12,
  },
  postDescription: {
    fontSize: 16,
    color: '#2C3E50',
    lineHeight: 24,
    marginBottom: 20,
  },
  postMeta: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 16,
    marginBottom: 20,
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#ECF0F1',
  },
  metaItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  metaText: {
    fontSize: 14,
    color: '#7F8C8D',
  },
  actions: {
    flexDirection: 'row',
    gap: 12,
  },
  upvoteButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 20,
    borderWidth: 2,
    borderColor: '#E74C3C',
    backgroundColor: '#FFF',
  },
  upvoteButtonActive: {
    backgroundColor: '#E74C3C',
    borderColor: '#E74C3C',
  },
  upvoteText: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#E74C3C',
  },
  upvoteTextActive: {
    color: '#FFF',
  },
  commentsContainer: {
    padding: 16,
  },
  commentsTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#2C3E50',
    marginBottom: 16,
  },
  commentCard: {
    backgroundColor: '#FFF',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
    elevation: 2,
  },
  commentHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
    gap: 8,
  },
  commentMeta: {
    flex: 1,
  },
  commentAuthor: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#2C3E50',
  },
  commentDate: {
    fontSize: 12,
    color: '#95A5A6',
  },
  commentText: {
    fontSize: 14,
    color: '#2C3E50',
    lineHeight: 20,
  },
  commentInput: {
    flexDirection: 'row',
    padding: 12,
    backgroundColor: '#FFF',
    borderTopWidth: 1,
    borderTopColor: '#BDC3C7',
    gap: 8,
  },
  input: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#BDC3C7',
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 10,
    fontSize: 14,
    maxHeight: 100,
    color: '#2C3E50',
  },
  sendButton: {
    backgroundColor: '#E74C3C',
    width: 44,
    height: 44,
    borderRadius: 22,
    justifyContent: 'center',
    alignItems: 'center',
  },
  sendButtonDisabled: {
    opacity: 0.6,
  },
});
